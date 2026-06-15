"""Billing, plans, invoices, notifications, admin."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from ..auth import get_current_user, require_admin, new_id, utcnow_iso
from ..db import get_db
from ..schemas import UpgradePlanIn
from ..services.mock_engine import PLANS, get_plan

router = APIRouter(tags=["billing"])


@router.get("/billing/plans")
async def list_plans():
    return PLANS


@router.get("/billing/subscription")
async def my_subscription(user: dict = Depends(get_current_user)):
    db = get_db()
    sub = await db.subscriptions.find_one({"user_id": user["id"]}, {"_id": 0})
    if not sub:
        sub = {"plan_id": "free", "status": "active"}
    sub["plan"] = get_plan(sub["plan_id"])
    return sub


@router.post("/billing/upgrade")
async def upgrade(payload: UpgradePlanIn, user: dict = Depends(get_current_user)):
    """Free-plan downgrade only — paid plans must go through /api/payments/checkout/plan (Stripe)."""
    db = get_db()
    plan = get_plan(payload.plan_id)
    if plan["id"] != "free":
        raise HTTPException(status_code=400, detail="Paid plans require Stripe checkout. Use /api/payments/checkout/plan.")
    await db.subscriptions.update_one(
        {"user_id": user["id"]},
        {"$set": {"plan_id": "free", "status": "active",
                  "started_at": utcnow_iso(), "renews_at": None}},
        upsert=True,
    )
    await db.users.update_one({"id": user["id"]}, {"$set": {"plan_id": "free"}})
    return {"ok": True, "plan_id": "free"}


@router.get("/billing/invoices")
async def invoices(user: dict = Depends(get_current_user)):
    db = get_db()
    items = await db.invoices.find({"user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(200)
    return items


# ----- Notifications -----
notifications_router = APIRouter(tags=["notifications"])


@notifications_router.get("/notifications")
async def list_notifications(user: dict = Depends(get_current_user)):
    db = get_db()
    items = await db.notifications.find({"user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(100)
    unread = sum(1 for n in items if not n.get("read"))
    return {"items": items, "unread": unread}


@notifications_router.post("/notifications/{nid}/read")
async def mark_read(nid: str, user: dict = Depends(get_current_user)):
    db = get_db()
    await db.notifications.update_one({"id": nid, "user_id": user["id"]}, {"$set": {"read": True}})
    return {"ok": True}


@notifications_router.post("/notifications/read-all")
async def mark_all_read(user: dict = Depends(get_current_user)):
    db = get_db()
    await db.notifications.update_many({"user_id": user["id"]}, {"$set": {"read": True}})
    return {"ok": True}


@notifications_router.get("/activity")
async def activity(user: dict = Depends(get_current_user)):
    db = get_db()
    items = await db.activity_logs.find({"user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(50)
    return items


# ----- Dashboard summary -----
@notifications_router.get("/dashboard/summary")
async def dashboard_summary(user: dict = Depends(get_current_user)):
    db = get_db()
    uid = user["id"]
    projects = await db.projects.count_documents({"user_id": uid})
    deployments = await db.deployments.count_documents({"user_id": uid})
    successful = await db.deployments.count_documents({"user_id": uid, "status": "success"})
    failed = await db.deployments.count_documents({"user_id": uid, "status": "failed"})
    domains = await db.domains.count_documents({"user_id": uid})
    purchased = await db.purchased_domains.count_documents({"user_id": uid})
    recent_deps = await db.deployments.find({"user_id": uid}, {"_id": 0, "logs": 0}).sort("created_at", -1).to_list(6)
    recent_projects = await db.projects.find({"user_id": uid}, {"_id": 0}).sort("created_at", -1).to_list(4)
    domain_health = await db.domains.find({"user_id": uid}, {"_id": 0}).sort("created_at", -1).to_list(5)
    return {
        "stats": {
            "projects": projects, "deployments": deployments, "successful": successful,
            "failed": failed, "domains": domains, "purchased": purchased,
        },
        "recent_deployments": recent_deps,
        "recent_projects": recent_projects,
        "domain_health": domain_health,
    }


# ----- Admin -----
admin_router = APIRouter(prefix="/admin", tags=["admin"])


@admin_router.get("/overview")
async def admin_overview(admin: dict = Depends(require_admin)):
    db = get_db()
    users = await db.users.count_documents({})
    projects = await db.projects.count_documents({})
    deployments = await db.deployments.count_documents({})
    failed = await db.deployments.count_documents({"status": "failed"})
    domains = await db.domains.count_documents({})
    purchased = await db.purchased_domains.count_documents({})
    invoices = await db.invoices.find({"status": "paid"}, {"_id": 0}).to_list(2000)
    revenue = round(sum(i.get("amount", 0) for i in invoices), 2)
    now = datetime.now(timezone.utc)
    expiring = []
    async for d in db.purchased_domains.find({}, {"_id": 0}):
        try:
            dt = datetime.fromisoformat(d["expires_at"])
            if 0 <= (dt - now).days <= 60:
                expiring.append({"domain": d["domain"], "expires_at": d["expires_at"], "user_id": d["user_id"]})
        except Exception:
            pass
    return {
        "stats": {
            "users": users, "projects": projects, "deployments": deployments,
            "failed_deployments": failed, "connected_domains": domains,
            "purchased_domains": purchased, "revenue_usd": revenue,
        },
        "expiring_domains": expiring[:10],
    }


@admin_router.get("/users")
async def admin_users(admin: dict = Depends(require_admin)):
    db = get_db()
    # Single-pipeline aggregation: avoids N+1 count_documents calls.
    pipeline = [
        {"$sort": {"created_at": -1}},
        {"$limit": 500},
        {"$lookup": {
            "from": "projects", "localField": "id", "foreignField": "user_id",
            "as": "_projects", "pipeline": [{"$project": {"_id": 1}}],
        }},
        {"$lookup": {
            "from": "domains", "localField": "id", "foreignField": "user_id",
            "as": "_domains", "pipeline": [{"$project": {"_id": 1}}],
        }},
        {"$addFields": {
            "projects": {"$size": "$_projects"},
            "domains": {"$size": "$_domains"},
        }},
        {"$project": {"_id": 0, "password_hash": 0, "_projects": 0, "_domains": 0}},
    ]
    return await db.users.aggregate(pipeline).to_list(500)


@admin_router.get("/activity")
async def admin_activity(admin: dict = Depends(require_admin)):
    db = get_db()
    items = await db.activity_logs.find({}, {"_id": 0}).sort("created_at", -1).to_list(200)
    return items


@admin_router.get("/deployments")
async def admin_deployments(admin: dict = Depends(require_admin)):
    db = get_db()
    items = await db.deployments.find({}, {"_id": 0, "logs": 0}).sort("created_at", -1).to_list(200)
    return items
