"""Mock service layer simulating deployment engine, reseller, DNS, SSL and billing.

In a future iteration these would be replaced with real provider clients
(AWS App Runner / ECS, Namecheap/Route53, Stripe). The interfaces stay stable.
"""
import asyncio
import random
import secrets
from datetime import datetime, timezone, timedelta
from typing import List, Dict


# ============= DEPLOYMENT ENGINE =============

FRAMEWORKS = ["Next.js", "React", "Vue", "SvelteKit", "Astro", "Nuxt", "Remix", "FastAPI", "Express", "Django"]

LOG_LINES_TEMPLATE = [
    "[engine] Cloning repository {repo}",
    "[engine] Checking out commit {sha}",
    "[engine] Detected framework: {framework}",
    "[engine] Installing dependencies (yarn install)",
    "[engine] Resolved 1,234 packages in 8.2s",
    "[engine] Running build command: {build_cmd}",
    "[engine] Compiling sources...",
    "[engine] Optimizing bundle (15 chunks)",
    "[engine] Uploading static assets to edge",
    "[engine] Warming up containers",
    "[engine] Health check passed",
    "[engine] Deployment promoted to {url}",
]


def generate_deployment_logs(repo: str, framework: str, build_cmd: str, status: str) -> List[Dict]:
    sha = secrets.token_hex(7)
    url = f"https://{secrets.token_hex(3)}.deploydock.app"
    base = datetime.now(timezone.utc) - timedelta(minutes=random.randint(2, 90))
    lines = []
    template = LOG_LINES_TEMPLATE if status != "failed" else LOG_LINES_TEMPLATE[:7] + [
        "[engine] ERROR: Module not found: 'react-router-dom/server'",
        "[engine] Build failed with exit code 1",
    ]
    for i, raw in enumerate(template):
        text = raw.format(repo=repo, sha=sha, framework=framework, build_cmd=build_cmd, url=url)
        level = "error" if "ERROR" in text or "failed" in text else ("warn" if "WARN" in text else "info")
        lines.append({
            "ts": (base + timedelta(seconds=i * 3)).isoformat(),
            "level": level,
            "text": text,
        })
    return lines


def simulate_deploy_status() -> str:
    return random.choices(
        ["success", "building", "queued", "failed"],
        weights=[60, 15, 10, 15],
    )[0]


# ============= DOMAIN RESELLER =============

TLDS = [
    {"tld": ".com", "price": 12.99},
    {"tld": ".io", "price": 39.99},
    {"tld": ".dev", "price": 14.99},
    {"tld": ".app", "price": 16.99},
    {"tld": ".ai", "price": 89.00},
    {"tld": ".co", "price": 24.99},
    {"tld": ".tech", "price": 9.99},
    {"tld": ".sh", "price": 49.00},
    {"tld": ".xyz", "price": 2.49},
    {"tld": ".so", "price": 29.99},
]


def search_domain(query: str) -> List[Dict]:
    """Return availability and pricing for the queried domain across TLDs."""
    base = query.strip().lower().split(".")[0]
    base = "".join(c for c in base if c.isalnum() or c == "-")[:32] or "yourdomain"
    results = []
    # deterministic-ish availability based on hash
    h = sum(ord(c) for c in base)
    for i, tld in enumerate(TLDS):
        available = ((h + i * 7) % 4) != 0
        results.append({
            "domain": f"{base}{tld['tld']}",
            "tld": tld["tld"],
            "price": tld["price"],
            "available": available,
            "premium": tld["tld"] in (".ai", ".sh") and ((h + i) % 3 == 0),
        })
    return results


def suggest_alternatives(query: str) -> List[Dict]:
    base = query.strip().lower().split(".")[0] or "yourdomain"
    prefixes = ["try", "get", "use", "join", "hey", "the"]
    suffixes = ["hq", "app", "io", "labs", "cloud", "co"]
    items = []
    for p in prefixes[:3]:
        items.append({"domain": f"{p}{base}.com", "price": 12.99, "available": True})
    for s in suffixes[:3]:
        items.append({"domain": f"{base}{s}.com", "price": 12.99, "available": True})
    return items


# ============= DNS / SSL =============

def generate_verification_records(domain: str) -> List[Dict]:
    token = secrets.token_hex(16)
    return [
        {"type": "TXT", "name": f"_deploydock-verify.{domain}", "value": f"deploydock-site-verification={token}", "ttl": 3600},
        {"type": "CNAME", "name": f"www.{domain}", "value": "edge.deploydock.app", "ttl": 3600},
        {"type": "A", "name": domain, "value": "76.76.21.42", "ttl": 3600},
    ]


def simulate_verify(domain: str) -> bool:
    # In real life we'd dig the TXT record. Here random 80% success.
    return random.random() < 0.85


def ssl_status_after_verify(verified: bool) -> str:
    if not verified:
        return "pending"
    return random.choices(["validating", "active"], weights=[20, 80])[0]


# ============= BILLING =============

PLANS = [
    {
        "id": "free",
        "name": "Free",
        "price": 0,
        "price_yearly": 0,
        "currency": "INR",
        "interval": "month",
        "limits": {"projects": 5, "deployments_per_month": 200, "domains": 1, "team_members": 1},
        "features": [
            "5 projects",
            "200 deployments/mo",
            "1 custom domain",
            "Community support",
            "deploydock.app subdomains",
        ],
    },
    {
        "id": "pro",
        "name": "Pro",
        "price": 699,
        "price_yearly": 6710,  # ~20% off vs 699*12
        "currency": "INR",
        "interval": "month",
        "limits": {"projects": 25, "deployments_per_month": 5000, "domains": 25, "team_members": 5},
        "features": [
            "25 projects",
            "5,000 deployments/mo",
            "25 custom domains",
            "Priority builds",
            "Email support",
            "Preview deployments",
        ],
        "highlighted": True,
    },
    {
        "id": "business",
        "name": "Business",
        "price": 2499,
        "price_yearly": 23990,
        "currency": "INR",
        "interval": "month",
        "limits": {"projects": -1, "deployments_per_month": -1, "domains": -1, "team_members": 25},
        "features": [
            "Unlimited projects",
            "Unlimited deployments",
            "Unlimited domains",
            "SSO + audit logs",
            "99.99% SLA",
            "Dedicated support",
        ],
    },
]


def get_plan(plan_id: str) -> Dict:
    for p in PLANS:
        if p["id"] == plan_id:
            return p
    return PLANS[0]


def get_plan_price(plan_id: str, interval: str = "month") -> float:
    """Return price as float. interval: 'month' or 'year'."""
    plan = get_plan(plan_id)
    if interval == "year":
        return float(plan.get("price_yearly", plan["price"] * 12))
    return float(plan["price"])
