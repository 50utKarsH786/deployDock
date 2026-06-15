"""Domains: attached domains (per-project) + marketplace + purchased + DNS."""
import random
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException
from ..auth import get_current_user, new_id, utcnow_iso
from ..db import get_db
from ..schemas import AttachDomainIn, PurchaseDomainIn, DnsRecordIn
from ..services.mock_engine import (
    search_domain, suggest_alternatives, generate_verification_records,
    simulate_verify, ssl_status_after_verify,
)

router = APIRouter(tags=["domains"])


# ----- Connected/attached domains -----
@router.get("/domains")
async def list_attached_domains(user: dict = Depends(get_current_user)):
    db = get_db()
    items = await db.domains.find({"user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(200)
    return items


@router.post("/domains/attach")
async def attach_domain(payload: AttachDomainIn, user: dict = Depends(get_current_user)):
    db = get_db()
    project = await db.projects.find_one({"id": payload.project_id, "user_id": user["id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    existing = await db.domains.find_one({"user_id": user["id"], "domain": payload.domain})
    if existing:
        raise HTTPException(status_code=400, detail="Domain already attached")
    domain = {
        "id": new_id(),
        "user_id": user["id"],
        "project_id": payload.project_id,
        "project_name": project["name"],
        "domain": payload.domain.lower().strip(),
        "is_primary": payload.set_primary,
        "verification_status": "pending",  # pending|verified|failed
        "ssl_status": "pending",  # pending|validating|active|failed
        "dns_propagation": "waiting",
        "verification_records": generate_verification_records(payload.domain),
        "created_at": utcnow_iso(),
        "last_checked_at": utcnow_iso(),
    }
    await db.domains.insert_one(domain)
    if payload.set_primary:
        await db.domains.update_many(
            {"user_id": user["id"], "project_id": payload.project_id, "id": {"$ne": domain["id"]}},
            {"$set": {"is_primary": False}},
        )
        await db.projects.update_one({"id": payload.project_id}, {"$set": {"primary_domain": payload.domain}})
    await db.notifications.insert_one({
        "id": new_id(), "user_id": user["id"], "type": "domain",
        "title": "Domain attached", "body": f"{payload.domain} awaiting DNS verification.",
        "read": False, "icon": "globe", "created_at": utcnow_iso(),
    })
    return {k: v for k, v in domain.items() if k != "_id"}


@router.post("/domains/{domain_id}/verify")
async def verify_domain(domain_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    d = await db.domains.find_one({"id": domain_id, "user_id": user["id"]})
    if not d:
        raise HTTPException(status_code=404, detail="Domain not found")
    ok = simulate_verify(d["domain"])
    ssl = ssl_status_after_verify(ok)
    update = {
        "verification_status": "verified" if ok else "failed",
        "ssl_status": ssl,
        "dns_propagation": "propagated" if ok else "waiting",
        "last_checked_at": utcnow_iso(),
    }
    await db.domains.update_one({"id": domain_id}, {"$set": update})
    await db.notifications.insert_one({
        "id": new_id(), "user_id": user["id"], "type": "domain",
        "title": "Verification " + ("succeeded" if ok else "failed"),
        "body": f"{d['domain']}: " + ("SSL " + ssl if ok else "DNS records not detected"),
        "read": False, "icon": "shield-check" if ok else "alert",
        "created_at": utcnow_iso(),
    })
    return {**d, **update, "_id": None}


@router.post("/domains/{domain_id}/primary")
async def set_primary(domain_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    d = await db.domains.find_one({"id": domain_id, "user_id": user["id"]})
    if not d:
        raise HTTPException(status_code=404, detail="Domain not found")
    await db.domains.update_many(
        {"user_id": user["id"], "project_id": d["project_id"]}, {"$set": {"is_primary": False}}
    )
    await db.domains.update_one({"id": domain_id}, {"$set": {"is_primary": True}})
    await db.projects.update_one({"id": d["project_id"]}, {"$set": {"primary_domain": d["domain"]}})
    return {"ok": True}


@router.delete("/domains/{domain_id}")
async def delete_domain(domain_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    res = await db.domains.delete_one({"id": domain_id, "user_id": user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Domain not found")
    await db.dns_records.delete_many({"domain_id": domain_id})
    return {"ok": True}


# ----- DNS records -----
@router.get("/domains/{domain_id}/dns")
async def list_dns(domain_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    d = await db.domains.find_one({"id": domain_id, "user_id": user["id"]})
    if not d:
        raise HTTPException(status_code=404, detail="Domain not found")
    records = await db.dns_records.find({"domain_id": domain_id}, {"_id": 0}).sort("created_at", 1).to_list(200)
    return {
        "domain": d["domain"],
        "nameservers": ["ns1.deploydock.app", "ns2.deploydock.app"],
        "dnssec": "disabled",
        "verification_records": d.get("verification_records", []),
        "records": records,
    }


@router.post("/domains/{domain_id}/dns")
async def add_dns(domain_id: str, payload: DnsRecordIn, user: dict = Depends(get_current_user)):
    db = get_db()
    d = await db.domains.find_one({"id": domain_id, "user_id": user["id"]})
    if not d:
        raise HTTPException(status_code=404, detail="Domain not found")
    rec = {
        "id": new_id(), "domain_id": domain_id,
        "type": payload.type.upper(), "name": payload.name, "value": payload.value,
        "ttl": payload.ttl, "priority": payload.priority,
        "created_at": utcnow_iso(),
    }
    await db.dns_records.insert_one(rec)
    return {k: v for k, v in rec.items() if k != "_id"}


@router.patch("/dns/{record_id}")
async def edit_dns(record_id: str, payload: DnsRecordIn, user: dict = Depends(get_current_user)):
    db = get_db()
    # ownership check via domain
    rec = await db.dns_records.find_one({"id": record_id})
    if not rec:
        raise HTTPException(status_code=404, detail="Record not found")
    domain = await db.domains.find_one({"id": rec["domain_id"], "user_id": user["id"]})
    if not domain:
        raise HTTPException(status_code=403, detail="Forbidden")
    update = {"type": payload.type.upper(), "name": payload.name, "value": payload.value,
              "ttl": payload.ttl, "priority": payload.priority}
    await db.dns_records.update_one({"id": record_id}, {"$set": update})
    return {**rec, **update, "_id": None}


@router.delete("/dns/{record_id}")
async def delete_dns(record_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    rec = await db.dns_records.find_one({"id": record_id})
    if not rec:
        raise HTTPException(status_code=404, detail="Record not found")
    domain = await db.domains.find_one({"id": rec["domain_id"], "user_id": user["id"]})
    if not domain:
        raise HTTPException(status_code=403, detail="Forbidden")
    await db.dns_records.delete_one({"id": record_id})
    return {"ok": True}


# ----- Marketplace -----
@router.get("/marketplace/search")
async def marketplace_search(q: str, user: dict = Depends(get_current_user)):
    return {
        "query": q,
        "results": search_domain(q),
        "suggestions": suggest_alternatives(q),
    }


@router.post("/marketplace/purchase")
async def purchase_domain(payload: PurchaseDomainIn, user: dict = Depends(get_current_user)):
    db = get_db()
    domain = payload.domain.lower().strip()
    existing = await db.purchased_domains.find_one({"user_id": user["id"], "domain": domain})
    if existing:
        raise HTTPException(status_code=400, detail="Domain already purchased")
    # find price
    results = search_domain(domain)
    price = 12.99
    for r in results:
        if r["domain"] == domain:
            price = r["price"]
            break
    expires = (datetime.now(timezone.utc) + timedelta(days=365 * payload.years)).isoformat()
    rec = {
        "id": new_id(),
        "user_id": user["id"],
        "domain": domain,
        "tld": "." + domain.split(".")[-1],
        "purchase_price": price * payload.years,
        "renewal_price": price,
        "years": payload.years,
        "auto_renew": payload.auto_renew,
        "expires_at": expires,
        "purchased_at": utcnow_iso(),
        "status": "active",
        "transfer_status": "locked",  # locked|unlocked|in_transfer
        "connected_project_id": None,
    }
    await db.purchased_domains.insert_one(rec)
    # invoice
    await db.invoices.insert_one({
        "id": new_id(),
        "user_id": user["id"],
        "amount": price * payload.years,
        "currency": "USD",
        "description": f"Domain purchase: {domain} ({payload.years}y)",
        "status": "paid",
        "type": "domain",
        "created_at": utcnow_iso(),
    })
    await db.notifications.insert_one({
        "id": new_id(), "user_id": user["id"], "type": "purchase",
        "title": "Domain purchased", "body": f"{domain} is now in your account.",
        "read": False, "icon": "shopping-cart", "created_at": utcnow_iso(),
    })
    return {k: v for k, v in rec.items() if k != "_id"}


@router.get("/marketplace/purchased")
async def list_purchased(user: dict = Depends(get_current_user)):
    db = get_db()
    items = await db.purchased_domains.find({"user_id": user["id"]}, {"_id": 0}).sort("purchased_at", -1).to_list(200)
    return items


@router.post("/marketplace/purchased/{pid}/renew")
async def renew(pid: str, user: dict = Depends(get_current_user)):
    db = get_db()
    d = await db.purchased_domains.find_one({"id": pid, "user_id": user["id"]})
    if not d:
        raise HTTPException(status_code=404, detail="Not found")
    new_expiry = (datetime.fromisoformat(d["expires_at"]) + timedelta(days=365)).isoformat()
    await db.purchased_domains.update_one({"id": pid}, {"$set": {"expires_at": new_expiry}})
    await db.invoices.insert_one({
        "id": new_id(), "user_id": user["id"], "amount": d["renewal_price"], "currency": "USD",
        "description": f"Renewal: {d['domain']} (1y)", "status": "paid", "type": "domain",
        "created_at": utcnow_iso(),
    })
    return {"ok": True, "expires_at": new_expiry}


@router.post("/marketplace/purchased/{pid}/auto-renew")
async def toggle_auto_renew(pid: str, user: dict = Depends(get_current_user)):
    db = get_db()
    d = await db.purchased_domains.find_one({"id": pid, "user_id": user["id"]})
    if not d:
        raise HTTPException(status_code=404, detail="Not found")
    new_val = not d.get("auto_renew", False)
    await db.purchased_domains.update_one({"id": pid}, {"$set": {"auto_renew": new_val}})
    return {"auto_renew": new_val}


@router.post("/marketplace/purchased/{pid}/transfer")
async def start_transfer(pid: str, user: dict = Depends(get_current_user)):
    db = get_db()
    d = await db.purchased_domains.find_one({"id": pid, "user_id": user["id"]})
    if not d:
        raise HTTPException(status_code=404, detail="Not found")
    await db.purchased_domains.update_one({"id": pid}, {"$set": {"transfer_status": "in_transfer"}})
    return {"ok": True, "auth_code": new_id().split("-")[0].upper()}
