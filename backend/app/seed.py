"""Seed demo data: admin + demo user + sample projects/deployments/domains/etc."""
import os
import random
from datetime import datetime, timezone, timedelta
from .auth import hash_password, new_id, utcnow_iso
from .db import get_db
from .services.mock_engine import (
    FRAMEWORKS, generate_deployment_logs, generate_verification_records, PLANS,
)


SAMPLE_PROJECTS = [
    {"name": "Nimbus Storefront", "slug": "nimbus-storefront", "framework": "Next.js",
     "repo_url": "github.com/aria/nimbus-storefront", "primary_domain": "nimbus.shop"},
    {"name": "Pulse Analytics", "slug": "pulse-analytics", "framework": "React",
     "repo_url": "github.com/aria/pulse-dashboard", "primary_domain": "app.getpulse.io"},
    {"name": "Lumen Docs", "slug": "lumen-docs", "framework": "Astro",
     "repo_url": "github.com/aria/lumen-docs", "primary_domain": "docs.lumen.dev"},
    {"name": "Cargo API", "slug": "cargo-api", "framework": "FastAPI",
     "repo_url": "github.com/aria/cargo-api", "primary_domain": "api.cargoship.app"},
    {"name": "Atlas Landing", "slug": "atlas-landing", "framework": "SvelteKit",
     "repo_url": "github.com/aria/atlas-landing", "primary_domain": "atlas.studio"},
]

SAMPLE_COMMITS = [
    "feat: refactor checkout flow",
    "fix: edge case in cart hydration",
    "chore: bump tailwind to 3.4",
    "perf: lazy-load product images",
    "feat: integrate Stripe webhooks",
    "refactor: split auth provider",
    "fix: dark mode flash on reload",
    "feat: ship CSV export endpoint",
    "docs: add architecture overview",
    "feat: enable PR previews",
]

CONNECTED_DOMAINS = [
    ("nimbus.shop", "Nimbus Storefront", True, "verified", "active"),
    ("www.nimbus.shop", "Nimbus Storefront", False, "verified", "active"),
    ("app.getpulse.io", "Pulse Analytics", True, "verified", "active"),
    ("docs.lumen.dev", "Lumen Docs", True, "verified", "active"),
    ("staging.lumen.dev", "Lumen Docs", False, "pending", "pending"),
    ("api.cargoship.app", "Cargo API", True, "verified", "validating"),
]

PURCHASED = [
    ("nimbus.shop", 12.99, 365 * 1, True),
    ("getpulse.io", 39.99, 365 * 2, True),
    ("lumen.dev", 14.99, 365 * 1, False),
    ("cargoship.app", 16.99, 30, True),       # expiring soon
    ("aria-builds.com", 12.99, 180, False),
    ("atlas.studio", 49.00, 365 * 3, True),
]


async def seed():
    db = get_db()

    # ---- indexes ----
    await db.users.create_index("email", unique=True)
    await db.projects.create_index("user_id")
    await db.deployments.create_index("user_id")
    await db.deployments.create_index("project_id")
    await db.domains.create_index("user_id")
    await db.purchased_domains.create_index("user_id")
    await db.invoices.create_index("user_id")
    await db.notifications.create_index("user_id")
    await db.activity_logs.create_index("user_id")

    # ---- admin ----
    admin_email = os.environ["ADMIN_EMAIL"].lower()
    admin_password = os.environ["ADMIN_PASSWORD"]
    admin = await db.users.find_one({"email": admin_email})
    if not admin:
        admin = {
            "id": new_id(), "email": admin_email, "name": "DeployDock Admin",
            "password_hash": hash_password(admin_password),
            "role": "admin", "plan_id": "business",
            "avatar_url": None, "auth_provider": "local",
            "created_at": utcnow_iso(),
        }
        await db.users.insert_one(admin)
        await db.subscriptions.insert_one({
            "id": new_id(), "user_id": admin["id"], "plan_id": "business",
            "status": "active", "started_at": utcnow_iso(), "renews_at": None,
        })

    # ---- demo user ----
    demo_email = os.environ["DEMO_USER_EMAIL"].lower()
    demo_password = os.environ["DEMO_USER_PASSWORD"]
    demo = await db.users.find_one({"email": demo_email})
    if demo:
        # already seeded
        return
    demo = {
        "id": new_id(), "email": demo_email, "name": "Aria Chen",
        "password_hash": hash_password(demo_password),
        "role": "user", "plan_id": "pro",
        "avatar_url": None, "auth_provider": "local",
        "created_at": (datetime.now(timezone.utc) - timedelta(days=45)).isoformat(),
    }
    await db.users.insert_one(demo)
    await db.subscriptions.insert_one({
        "id": new_id(), "user_id": demo["id"], "plan_id": "pro", "status": "active",
        "started_at": (datetime.now(timezone.utc) - timedelta(days=45)).isoformat(),
        "renews_at": (datetime.now(timezone.utc) + timedelta(days=15)).isoformat(),
    })

    # ---- projects ----
    project_ids = {}
    for i, p in enumerate(SAMPLE_PROJECTS):
        pid = new_id()
        project_ids[p["name"]] = pid
        env_vars = [
            {"id": new_id(), "key": "NODE_ENV", "value": "production"},
            {"id": new_id(), "key": "API_URL", "value": "https://" + p["primary_domain"] + "/api"},
        ]
        if p["framework"] == "FastAPI":
            env_vars = [
                {"id": new_id(), "key": "MONGO_URL", "value": "mongodb://prod-cluster"},
                {"id": new_id(), "key": "REDIS_URL", "value": "redis://prod-cache:6379"},
            ]
        await db.projects.insert_one({
            "id": pid, "user_id": demo["id"], "name": p["name"], "slug": p["slug"],
            "framework": p["framework"], "repo_url": p["repo_url"],
            "branch": "main", "build_command": "yarn build" if p["framework"] != "FastAPI" else "pip install -r requirements.txt",
            "install_command": "yarn install" if p["framework"] != "FastAPI" else "pip install -r requirements.txt",
            "output_dir": "build" if p["framework"] != "FastAPI" else ".",
            "env_vars": env_vars,
            "primary_domain": p["primary_domain"],
            "latest_status": "success",
            "created_at": (datetime.now(timezone.utc) - timedelta(days=30 - i * 4)).isoformat(),
        })
        # 4-6 deployments per project, varied statuses
        n = random.randint(4, 6)
        for j in range(n):
            status = "success"
            if j == 0 and i == 1:
                status = "failed"
            elif j == 0 and i == 3:
                status = "building"
            elif j == n - 1 and i == 4:
                status = "failed"
            sha = new_id().split("-")[0][:7]
            created = datetime.now(timezone.utc) - timedelta(hours=j * 8 + i * 2)
            await db.deployments.insert_one({
                "id": new_id(), "project_id": pid, "user_id": demo["id"],
                "status": status, "commit_sha": sha,
                "commit_message": random.choice(SAMPLE_COMMITS),
                "branch": "main", "framework": p["framework"],
                "build_command": "yarn build",
                "trigger": random.choice(["git-push", "manual", "redeploy"]),
                "duration_sec": random.randint(22, 210),
                "url": f"https://{p['slug']}-{sha}.deploydock.app",
                "logs": generate_deployment_logs(p["repo_url"], p["framework"], "yarn build", status),
                "created_at": created.isoformat(),
            })
        # update latest
        if i == 1:
            await db.projects.update_one({"id": pid}, {"$set": {"latest_status": "success"}})
        elif i == 3:
            await db.projects.update_one({"id": pid}, {"$set": {"latest_status": "building"}})

    # ---- connected domains ----
    for dom, proj_name, primary, vstatus, sslstat in CONNECTED_DOMAINS:
        proj_id = project_ids.get(proj_name)
        if not proj_id:
            continue
        did = new_id()
        await db.domains.insert_one({
            "id": did, "user_id": demo["id"], "project_id": proj_id, "project_name": proj_name,
            "domain": dom, "is_primary": primary,
            "verification_status": vstatus,
            "ssl_status": sslstat,
            "dns_propagation": "propagated" if vstatus == "verified" else "waiting",
            "verification_records": generate_verification_records(dom),
            "created_at": (datetime.now(timezone.utc) - timedelta(days=random.randint(2, 30))).isoformat(),
            "last_checked_at": utcnow_iso(),
        })
        # sample dns records for some
        if vstatus == "verified":
            await db.dns_records.insert_many([
                {"id": new_id(), "domain_id": did, "type": "A", "name": dom, "value": "76.76.21.42",
                 "ttl": 3600, "priority": None, "created_at": utcnow_iso()},
                {"id": new_id(), "domain_id": did, "type": "CNAME", "name": f"www.{dom}",
                 "value": "edge.deploydock.app", "ttl": 3600, "priority": None, "created_at": utcnow_iso()},
                {"id": new_id(), "domain_id": did, "type": "MX", "name": dom, "value": "mx1.improvmx.com",
                 "ttl": 3600, "priority": 10, "created_at": utcnow_iso()},
                {"id": new_id(), "domain_id": did, "type": "TXT", "name": dom,
                 "value": "v=spf1 include:_spf.improvmx.com ~all", "ttl": 3600, "priority": None,
                 "created_at": utcnow_iso()},
            ])

    # ---- purchased ----
    for dom, price, days, auto in PURCHASED:
        await db.purchased_domains.insert_one({
            "id": new_id(), "user_id": demo["id"], "domain": dom, "tld": "." + dom.split(".")[-1],
            "purchase_price": price, "renewal_price": price, "years": 1, "auto_renew": auto,
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(),
            "purchased_at": (datetime.now(timezone.utc) - timedelta(days=365 - days if days < 365 else 30)).isoformat(),
            "status": "active", "transfer_status": "locked", "connected_project_id": None,
        })

    # ---- invoices (INR) ----
    for i, desc, amt, typ in [
        (1, "Pro plan – monthly", 699.0, "subscription"),
        (2, "Pro plan – monthly", 699.0, "subscription"),
        (3, "Domain purchase: getpulse.io (2y)", 6566.0, "domain"),
        (4, "Domain purchase: nimbus.shop (1y)", 1078.0, "domain"),
        (5, "Domain purchase: atlas.studio (3y)", 12201.0, "domain"),
        (6, "Pro plan – monthly", 699.0, "subscription"),
    ]:
        await db.invoices.insert_one({
            "id": new_id(), "user_id": demo["id"], "amount": amt, "currency": "INR",
            "description": desc, "status": "paid", "type": typ,
            "created_at": (datetime.now(timezone.utc) - timedelta(days=i * 7)).isoformat(),
        })

    # ---- notifications ----
    notifs = [
        ("deployment", "Deployment failed", "Pulse Analytics build #a1f8c failed: dependency error", "alert"),
        ("deployment", "Deployment succeeded", "Nimbus Storefront promoted to production in 42s", "rocket"),
        ("domain", "SSL certificate active", "docs.lumen.dev is now serving over HTTPS", "shield-check"),
        ("domain", "Domain expiring soon", "cargoship.app expires in 30 days", "calendar"),
        ("purchase", "Domain purchased", "atlas.studio is now in your account", "shopping-cart"),
        ("billing", "Invoice paid", "Pro plan – monthly ₹699", "credit-card"),
    ]
    for i, (t, title, body, icon) in enumerate(notifs):
        await db.notifications.insert_one({
            "id": new_id(), "user_id": demo["id"], "type": t, "title": title,
            "body": body, "read": i > 2, "icon": icon,
            "created_at": (datetime.now(timezone.utc) - timedelta(hours=i * 6)).isoformat(),
        })

    # ---- activity logs ----
    actions = [
        ("project.create", "Atlas Landing"), ("deployment.success", "Nimbus Storefront"),
        ("domain.attach", "docs.lumen.dev"), ("domain.verify", "app.getpulse.io"),
        ("domain.purchase", "atlas.studio"), ("billing.upgrade", "pro"),
        ("project.create", "Cargo API"), ("deployment.failed", "Pulse Analytics"),
    ]
    for i, (action, target) in enumerate(actions):
        await db.activity_logs.insert_one({
            "id": new_id(), "user_id": demo["id"], "action": action, "target": target,
            "created_at": (datetime.now(timezone.utc) - timedelta(hours=i * 5)).isoformat(),
        })
