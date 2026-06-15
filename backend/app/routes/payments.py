"""Stripe Checkout integration — plan subscriptions (one-time renewable payments) + domain purchases.

Following the platform's Stripe playbook:
- All amounts are server-defined (PLAN PRICES + domain_price lookup).
- Frontend supplies only `origin_url`; backend builds success/cancel URLs.
- Every checkout writes a payment_transactions row (status=initiated) BEFORE redirect.
- Polling + webhook both reconcile status idempotently (transaction must be unpaid before applying side-effects).
"""
import os
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Literal
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from emergentintegrations.payments.stripe.checkout import (
    StripeCheckout, CheckoutSessionRequest,
)

from ..auth import get_current_user, new_id, utcnow_iso
from ..db import get_db
from ..services.mock_engine import get_plan, get_plan_price, search_domain


router = APIRouter(prefix="/payments", tags=["payments"])


def _checkout(request: Request) -> StripeCheckout:
    api_key = os.environ["STRIPE_API_KEY"]
    host_url = str(request.base_url).rstrip("/")
    webhook_url = f"{host_url}/api/webhook/stripe"
    return StripeCheckout(api_key=api_key, webhook_url=webhook_url)


# ---------- Schemas ----------
class PlanCheckoutIn(BaseModel):
    plan_id: Literal["pro", "business"]
    interval: Literal["month", "year"] = "month"
    origin_url: str


class DomainCheckoutIn(BaseModel):
    domain: str
    years: int = 1
    auto_renew: bool = True
    origin_url: str


# ---------- Create checkout sessions ----------
@router.post("/checkout/plan")
async def checkout_plan(payload: PlanCheckoutIn, request: Request, user: dict = Depends(get_current_user)):
    plan = get_plan(payload.plan_id)
    if plan["id"] == "free":
        raise HTTPException(status_code=400, detail="Free plan does not require payment")
    amount = get_plan_price(payload.plan_id, payload.interval)
    origin = payload.origin_url.rstrip("/")
    success_url = f"{origin}/billing/success?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{origin}/billing?canceled=1"

    metadata = {
        "user_id": user["id"],
        "kind": "plan",
        "plan_id": plan["id"],
        "interval": payload.interval,
    }
    checkout = _checkout(request)
    session = await checkout.create_checkout_session(CheckoutSessionRequest(
        amount=float(amount), currency="inr",
        success_url=success_url, cancel_url=cancel_url, metadata=metadata,
    ))

    db = get_db()
    await db.payment_transactions.insert_one({
        "id": new_id(), "user_id": user["id"],
        "session_id": session.session_id,
        "amount": float(amount), "currency": "INR",
        "kind": "plan", "plan_id": plan["id"], "interval": payload.interval,
        "status": "initiated", "payment_status": "pending",
        "metadata": metadata,
        "created_at": utcnow_iso(),
    })
    return {"url": session.url, "session_id": session.session_id}


@router.post("/checkout/domain")
async def checkout_domain(payload: DomainCheckoutIn, request: Request, user: dict = Depends(get_current_user)):
    db = get_db()
    domain = payload.domain.lower().strip()
    # avoid double-purchase
    if await db.purchased_domains.find_one({"user_id": user["id"], "domain": domain}):
        raise HTTPException(status_code=400, detail="Domain already purchased")
    # find authoritative price (server-side)
    price = 999.0  # INR default per year
    for r in search_domain(domain):
        if r["domain"] == domain:
            # mock_engine stores USD float; convert ~83x then round to nearest 49
            price = round(r["price"] * 83 / 49) * 49 + 49
            break
    amount = float(price * payload.years)
    origin = payload.origin_url.rstrip("/")
    success_url = f"{origin}/marketplace/success?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{origin}/marketplace?canceled=1"

    metadata = {
        "user_id": user["id"], "kind": "domain", "domain": domain,
        "years": str(payload.years), "auto_renew": "1" if payload.auto_renew else "0",
        "renewal_price": str(price),
    }
    checkout = _checkout(request)
    session = await checkout.create_checkout_session(CheckoutSessionRequest(
        amount=amount, currency="inr",
        success_url=success_url, cancel_url=cancel_url, metadata=metadata,
    ))

    await db.payment_transactions.insert_one({
        "id": new_id(), "user_id": user["id"],
        "session_id": session.session_id,
        "amount": amount, "currency": "INR",
        "kind": "domain", "domain": domain,
        "status": "initiated", "payment_status": "pending",
        "metadata": metadata,
        "created_at": utcnow_iso(),
    })
    return {"url": session.url, "session_id": session.session_id}


# ---------- Apply side effects idempotently ----------
async def _apply_paid(db, tx: dict):
    """Apply the post-payment business logic, exactly once."""
    if tx.get("applied"):
        return
    meta = tx.get("metadata", {})
    if tx["kind"] == "plan":
        plan_id = meta["plan_id"]
        interval = meta.get("interval", "month")
        plan = get_plan(plan_id)
        delta = timedelta(days=365 if interval == "year" else 30)
        await db.subscriptions.update_one(
            {"user_id": tx["user_id"]},
            {"$set": {
                "plan_id": plan_id, "status": "active",
                "started_at": utcnow_iso(),
                "renews_at": (datetime.now(timezone.utc) + delta).isoformat(),
                "interval": interval,
            }},
            upsert=True,
        )
        await db.users.update_one({"id": tx["user_id"]}, {"$set": {"plan_id": plan_id}})
        await db.invoices.insert_one({
            "id": new_id(), "user_id": tx["user_id"],
            "amount": tx["amount"], "currency": "INR",
            "description": f"{plan['name']} plan – {interval}ly",
            "status": "paid", "type": "subscription",
            "session_id": tx["session_id"],
            "created_at": utcnow_iso(),
        })
        await db.notifications.insert_one({
            "id": new_id(), "user_id": tx["user_id"], "type": "billing",
            "title": "Plan activated", "body": f"{plan['name']} {interval}ly · ₹{tx['amount']:.0f}",
            "read": False, "icon": "credit-card", "created_at": utcnow_iso(),
        })
    elif tx["kind"] == "domain":
        domain = meta["domain"]
        years = int(meta.get("years", "1"))
        auto_renew = meta.get("auto_renew") == "1"
        renewal_price = float(meta.get("renewal_price", tx["amount"]))
        expires = (datetime.now(timezone.utc) + timedelta(days=365 * years)).isoformat()
        await db.purchased_domains.insert_one({
            "id": new_id(), "user_id": tx["user_id"], "domain": domain,
            "tld": "." + domain.split(".")[-1],
            "purchase_price": tx["amount"], "renewal_price": renewal_price,
            "years": years, "auto_renew": auto_renew,
            "expires_at": expires, "purchased_at": utcnow_iso(),
            "status": "active", "transfer_status": "locked", "connected_project_id": None,
        })
        await db.invoices.insert_one({
            "id": new_id(), "user_id": tx["user_id"],
            "amount": tx["amount"], "currency": "INR",
            "description": f"Domain purchase: {domain} ({years}y)",
            "status": "paid", "type": "domain",
            "session_id": tx["session_id"],
            "created_at": utcnow_iso(),
        })
        await db.notifications.insert_one({
            "id": new_id(), "user_id": tx["user_id"], "type": "purchase",
            "title": "Domain purchased", "body": f"{domain} is now in your account.",
            "read": False, "icon": "shopping-cart", "created_at": utcnow_iso(),
        })
    await db.payment_transactions.update_one({"id": tx["id"]}, {"$set": {"applied": True}})


# ---------- Status polling ----------
@router.get("/checkout/status/{session_id}")
async def checkout_status(session_id: str, request: Request, user: dict = Depends(get_current_user)):
    db = get_db()
    tx = await db.payment_transactions.find_one({"session_id": session_id, "user_id": user["id"]})
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    checkout = _checkout(request)
    status = await checkout.get_checkout_status(session_id)
    await db.payment_transactions.update_one(
        {"session_id": session_id},
        {"$set": {"status": status.status, "payment_status": status.payment_status,
                  "updated_at": utcnow_iso()}},
    )
    if status.payment_status == "paid" and not tx.get("applied"):
        # reload to avoid race
        fresh = await db.payment_transactions.find_one({"session_id": session_id})
        if not fresh.get("applied"):
            await _apply_paid(db, fresh)
    return {
        "status": status.status,
        "payment_status": status.payment_status,
        "amount_total": status.amount_total,
        "currency": status.currency,
        "kind": tx["kind"],
        "metadata": status.metadata,
    }


# ---------- Webhook ----------
webhook_router = APIRouter(tags=["payments"])


@webhook_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    sig = request.headers.get("Stripe-Signature", "")
    checkout = _checkout(request)
    try:
        event = await checkout.handle_webhook(body, sig)
    except Exception as e:
        # invalid signature, malformed body, etc — never 5xx the app
        raise HTTPException(status_code=400, detail=f"webhook rejected: {e}")
    db = get_db()
    if event.payment_status == "paid":
        tx = await db.payment_transactions.find_one({"session_id": event.session_id})
        if tx and not tx.get("applied"):
            await db.payment_transactions.update_one(
                {"session_id": event.session_id},
                {"$set": {"payment_status": "paid", "updated_at": utcnow_iso()}},
            )
            fresh = await db.payment_transactions.find_one({"session_id": event.session_id})
            await _apply_paid(db, fresh)
    return {"received": True}
