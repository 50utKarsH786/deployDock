"""Razorpay integration — orders + payment verification + webhook.

Frontend opens the Razorpay Checkout modal with the order_id from `/create-order`.
On success the modal returns {payment_id, order_id, signature} — we verify the signature
server-side via `/verify-payment` and only then apply business side-effects.

This is intentionally idempotent (`applied` flag on payment_transactions).
"""
import os
import hmac
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Optional, Literal
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
import io
from pydantic import BaseModel
import razorpay

from ..auth import get_current_user, new_id, utcnow_iso
from ..db import get_db
from ..services.mock_engine import get_plan, get_plan_price, search_domain
from ..services.gst_invoice import (
    compute_tax, build_invoice_number, hsn_for_type, generate_invoice_pdf,
)


router = APIRouter(prefix="/payments", tags=["payments"])


def _rzp() -> razorpay.Client:
    return razorpay.Client(auth=(
        os.environ.get("RAZORPAY_KEY_ID", "rzp_test_REPLACE_ME"),
        os.environ.get("RAZORPAY_KEY_SECRET", "REPLACE_ME"),
    ))


def _verify_signature(order_id: str, payment_id: str, signature: str) -> bool:
    secret = os.environ.get("RAZORPAY_KEY_SECRET", "")
    body = f"{order_id}|{payment_id}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


# ---------- Schemas ----------
class PlanOrderIn(BaseModel):
    plan_id: Literal["pro", "business"]
    interval: Literal["month", "year"] = "month"


class DomainOrderIn(BaseModel):
    domain: str
    years: int = 1
    auto_renew: bool = True


class VerifyIn(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


# ---------- Public config (frontend needs key id) ----------
@router.get("/config")
async def public_config():
    return {
        "razorpay_key_id": os.environ.get("RAZORPAY_KEY_ID", "rzp_test_REPLACE_ME"),
        "company_name": os.environ.get("COMPANY_NAME", "DeployDock Labs Pvt Ltd"),
        "currency": "INR",
    }


# ---------- Create order ----------
def _server_domain_price_inr(domain: str) -> float:
    """Deterministic INR price for a given domain (mirrors prior Stripe conversion)."""
    base = 999.0
    for r in search_domain(domain):
        if r["domain"] == domain:
            base = round(r["price"] * 83 / 49) * 49 + 49
            break
    return float(base)


@router.post("/order/plan")
async def create_plan_order(payload: PlanOrderIn, user: dict = Depends(get_current_user)):
    plan = get_plan(payload.plan_id)
    if plan["id"] == "free":
        raise HTTPException(status_code=400, detail="Free plan does not require payment")
    amount_inr = get_plan_price(payload.plan_id, payload.interval)
    amount_paise = int(round(amount_inr * 100))
    try:
        order = _rzp().order.create({
            "amount": amount_paise, "currency": "INR",
            "receipt": f"plan-{user['id'][:8]}-{int(datetime.now(timezone.utc).timestamp())}"[:40],
            "payment_capture": 1,
            "notes": {"user_id": user["id"], "kind": "plan",
                      "plan_id": plan["id"], "interval": payload.interval},
        })
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Razorpay error: {e}")
    db = get_db()
    await db.payment_transactions.insert_one({
        "id": new_id(), "user_id": user["id"],
        "order_id": order["id"], "payment_id": None,
        "amount": amount_inr, "currency": "INR",
        "kind": "plan", "plan_id": plan["id"], "interval": payload.interval,
        "status": "created", "payment_status": "pending",
        "metadata": {"kind": "plan", "plan_id": plan["id"], "interval": payload.interval},
        "applied": False, "created_at": utcnow_iso(),
    })
    return {
        "order_id": order["id"], "amount": amount_paise, "currency": "INR",
        "key_id": os.environ.get("RAZORPAY_KEY_ID", ""),
        "plan_name": plan["name"], "interval": payload.interval,
        "user": {"name": user.get("name"), "email": user.get("email")},
    }


@router.post("/order/domain")
async def create_domain_order(payload: DomainOrderIn, user: dict = Depends(get_current_user)):
    db = get_db()
    domain = payload.domain.lower().strip()
    if await db.purchased_domains.find_one({"user_id": user["id"], "domain": domain}):
        raise HTTPException(status_code=400, detail="Domain already purchased")
    price = _server_domain_price_inr(domain)
    amount_inr = float(price * payload.years)
    amount_paise = int(round(amount_inr * 100))
    try:
        order = _rzp().order.create({
            "amount": amount_paise, "currency": "INR",
            "receipt": f"dom-{user['id'][:8]}-{int(datetime.now(timezone.utc).timestamp())}"[:40],
            "payment_capture": 1,
            "notes": {"user_id": user["id"], "kind": "domain", "domain": domain,
                      "years": str(payload.years), "auto_renew": "1" if payload.auto_renew else "0",
                      "renewal_price": str(price)},
        })
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Razorpay error: {e}")
    await db.payment_transactions.insert_one({
        "id": new_id(), "user_id": user["id"],
        "order_id": order["id"], "payment_id": None,
        "amount": amount_inr, "currency": "INR",
        "kind": "domain", "domain": domain,
        "status": "created", "payment_status": "pending",
        "metadata": {"kind": "domain", "domain": domain, "years": str(payload.years),
                     "auto_renew": "1" if payload.auto_renew else "0",
                     "renewal_price": str(price)},
        "applied": False, "created_at": utcnow_iso(),
    })
    return {
        "order_id": order["id"], "amount": amount_paise, "currency": "INR",
        "key_id": os.environ.get("RAZORPAY_KEY_ID", ""),
        "domain": domain,
        "user": {"name": user.get("name"), "email": user.get("email")},
    }


# ---------- Apply side-effects idempotently ----------
async def _next_invoice_seq(db) -> int:
    res = await db.invoice_counters.find_one_and_update(
        {"_id": "global"}, {"$inc": {"seq": 1}},
        upsert=True, return_document=True,
    )
    return res["seq"] if res else 1


async def _apply_paid(db, tx: dict):
    if tx.get("applied"):
        return
    meta = tx.get("metadata", {})
    seq = await _next_invoice_seq(db)
    invoice_number = build_invoice_number(seq)
    common = {
        "id": new_id(), "user_id": tx["user_id"],
        "amount": tx["amount"], "currency": "INR",
        "status": "paid", "number": invoice_number,
        "order_id": tx["order_id"], "payment_id": tx.get("payment_id"),
        "payment_method": "Razorpay",
        "created_at": utcnow_iso(),
    }
    if tx["kind"] == "plan":
        plan_id = meta["plan_id"]
        interval = meta.get("interval", "month")
        plan = get_plan(plan_id)
        delta = timedelta(days=365 if interval == "year" else 30)
        await db.subscriptions.update_one(
            {"user_id": tx["user_id"]},
            {"$set": {"plan_id": plan_id, "status": "active",
                      "started_at": utcnow_iso(),
                      "renews_at": (datetime.now(timezone.utc) + delta).isoformat(),
                      "interval": interval}},
            upsert=True,
        )
        await db.users.update_one({"id": tx["user_id"]}, {"$set": {"plan_id": plan_id}})
        await db.invoices.insert_one({
            **common,
            "description": f"{plan['name']} plan – {interval}ly",
            "type": "subscription",
        })
        await db.notifications.insert_one({
            "id": new_id(), "user_id": tx["user_id"], "type": "billing",
            "title": "Plan activated",
            "body": f"{plan['name']} {interval}ly · ₹{tx['amount']:.0f}",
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
            **common,
            "description": f"Domain purchase: {domain} ({years}y)",
            "type": "domain",
        })
        await db.notifications.insert_one({
            "id": new_id(), "user_id": tx["user_id"], "type": "purchase",
            "title": "Domain purchased", "body": f"{domain} is now in your account.",
            "read": False, "icon": "shopping-cart", "created_at": utcnow_iso(),
        })
    await db.payment_transactions.update_one({"id": tx["id"]}, {"$set": {
        "applied": True, "payment_status": "paid", "updated_at": utcnow_iso(),
    }})


# ---------- Verify after checkout ----------
@router.post("/verify")
async def verify_payment(payload: VerifyIn, user: dict = Depends(get_current_user)):
    if not _verify_signature(payload.razorpay_order_id, payload.razorpay_payment_id, payload.razorpay_signature):
        raise HTTPException(status_code=400, detail="Invalid payment signature")
    db = get_db()
    tx = await db.payment_transactions.find_one({"order_id": payload.razorpay_order_id, "user_id": user["id"]})
    if not tx:
        raise HTTPException(status_code=404, detail="Order not found")
    await db.payment_transactions.update_one(
        {"id": tx["id"]},
        {"$set": {"payment_id": payload.razorpay_payment_id, "status": "captured",
                  "payment_status": "paid", "updated_at": utcnow_iso()}},
    )
    fresh = await db.payment_transactions.find_one({"id": tx["id"]})
    await _apply_paid(db, fresh)
    return {"ok": True, "kind": tx["kind"]}


# ---------- Webhook (Razorpay → us) ----------
webhook_router = APIRouter(tags=["payments"])


@webhook_router.post("/webhook/razorpay")
async def razorpay_webhook(request: Request):
    body = await request.body()
    sig = request.headers.get("X-Razorpay-Signature", "")
    secret = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")
    if not secret:
        return Response(status_code=400, content="webhook secret not configured")
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        return Response(status_code=400, content="invalid signature")
    import json
    try:
        event = json.loads(body)
    except Exception:
        return Response(status_code=400, content="invalid body")

    if event.get("event") == "payment.captured":
        payment = event["payload"]["payment"]["entity"]
        order_id = payment.get("order_id")
        payment_id = payment.get("id")
        db = get_db()
        tx = await db.payment_transactions.find_one({"order_id": order_id})
        if tx and not tx.get("applied"):
            await db.payment_transactions.update_one(
                {"id": tx["id"]},
                {"$set": {"payment_id": payment_id, "status": "captured",
                          "payment_status": "paid", "updated_at": utcnow_iso()}},
            )
            fresh = await db.payment_transactions.find_one({"id": tx["id"]})
            await _apply_paid(db, fresh)
    return {"received": True}


# ---------- GST invoice PDF download ----------
invoices_router = APIRouter(prefix="/invoices", tags=["invoices"])


@invoices_router.get("/{invoice_id}/pdf")
async def invoice_pdf(invoice_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    inv = await db.invoices.find_one({"id": invoice_id, "user_id": user["id"]}, {"_id": 0})
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    customer = await db.users.find_one({"id": user["id"]}, {"_id": 0, "password_hash": 0})
    pdf = generate_invoice_pdf(inv, customer or user)
    filename = f"DeployDock-{(inv.get('number') or inv['id'][:8]).replace('/', '-')}.pdf"
    return StreamingResponse(
        io.BytesIO(pdf), media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@invoices_router.get("/{invoice_id}/preview")
async def invoice_preview(invoice_id: str, user: dict = Depends(get_current_user)):
    """Return computed GST breakdown for UI preview."""
    db = get_db()
    inv = await db.invoices.find_one({"id": invoice_id, "user_id": user["id"]}, {"_id": 0})
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    tax = compute_tax(float(inv["amount"]), (user.get("billing_state") or os.environ.get("COMPANY_STATE", "Karnataka")))
    return {
        "invoice": inv,
        "tax": tax,
        "hsn": hsn_for_type(inv.get("type", "subscription")),
        "company": {
            "name": os.environ.get("COMPANY_NAME"),
            "gstin": os.environ.get("COMPANY_GSTIN", ""),
            "state": os.environ.get("COMPANY_STATE"),
        },
    }
