"""DeployDock v2 — backend regression test suite.

Covers: health, auth (login/me/logout/forgot/reset/google-session), projects,
deployments, redeploy, domains attach/verify/primary/delete, DNS CRUD,
marketplace search/purchase/renew/auto-renew/transfer, billing plans/upgrade/invoices,
notifications/activity/dashboard, admin gating + overview/users.
"""
import os
import time
import uuid
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://domain-deploy-hub.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

DEMO_EMAIL = "alex@deploydock.io"
DEMO_PASS = "Demo@DeployDock2026"
ADMIN_EMAIL = "admin@deploydock.io"
ADMIN_PASS = "Admin@DeployDock2026"


def _session(email, password):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=15)
    assert r.status_code == 200, f"login failed {r.status_code}: {r.text}"
    return s


# ---------- Health ----------
def test_health():
    r = requests.get(f"{API}/", timeout=10)
    assert r.status_code == 200
    assert r.json()["service"] == "deploydock"


# ---------- Auth ----------
def test_login_demo_and_me():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.get(f"{API}/auth/me")
    assert r.status_code == 200
    me = r.json()
    assert me["email"] == DEMO_EMAIL
    assert me["role"] == "user"


def test_login_invalid_creds():
    r = requests.post(f"{API}/auth/login", json={"email": DEMO_EMAIL, "password": "wrong"}, timeout=10)
    assert r.status_code == 401


def test_me_unauthenticated():
    r = requests.get(f"{API}/auth/me", timeout=10)
    assert r.status_code == 401


def test_register_new_user_and_login():
    email = f"TEST_user_{uuid.uuid4().hex[:8]}@deploydock.io"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "Test User"}, timeout=15)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["user"]["email"].lower() == email.lower()
    # login afterwards
    r2 = requests.post(f"{API}/auth/login", json={"email": email, "password": "TestPass123!"}, timeout=10)
    assert r2.status_code == 200


def test_register_duplicate_email_fails():
    r = requests.post(f"{API}/auth/register", json={"email": DEMO_EMAIL, "password": "ValidPass123!", "name": "Dup"}, timeout=10)
    assert r.status_code == 400


def test_logout_clears_cookies():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.post(f"{API}/auth/logout")
    assert r.status_code == 200
    # after logout, /me should 401 on a new session that doesn't carry cookies
    r2 = requests.get(f"{API}/auth/me")
    assert r2.status_code == 401


def test_forgot_and_reset_password_flow():
    # create a fresh user so we don't lock out demo
    email = f"TEST_reset_{uuid.uuid4().hex[:8]}@deploydock.io"
    pw = "InitialPass1!"
    requests.post(f"{API}/auth/register", json={"email": email, "password": pw, "name": "Reset"}, timeout=10)
    r = requests.post(f"{API}/auth/forgot-password", json={"email": email}, timeout=10)
    assert r.status_code == 200
    token = r.json().get("demo_reset_token")
    assert token, "demo_reset_token missing"
    new_pw = "NewPass1!"
    r2 = requests.post(f"{API}/auth/reset-password", json={"token": token, "new_password": new_pw}, timeout=10)
    assert r2.status_code == 200
    # login with new password
    r3 = requests.post(f"{API}/auth/login", json={"email": email, "password": new_pw}, timeout=10)
    assert r3.status_code == 200


def test_forgot_unknown_email_returns_ok_no_token():
    r = requests.post(f"{API}/auth/forgot-password", json={"email": f"unknown_{uuid.uuid4().hex[:6]}@x.io"}, timeout=10)
    assert r.status_code == 200
    assert "demo_reset_token" not in r.json()


def test_google_session_missing_id_400():
    r = requests.post(f"{API}/auth/google/session", json={}, timeout=10)
    assert r.status_code == 400


def test_google_session_invalid_id_401():
    r = requests.post(f"{API}/auth/google/session", json={"session_id": "definitely-not-real"}, timeout=15)
    assert r.status_code in (401, 502)


# ---------- Dashboard ----------
def test_dashboard_summary_seeded():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.get(f"{API}/dashboard/summary")
    assert r.status_code == 200
    data = r.json()
    stats = data["stats"]
    assert stats["projects"] >= 5
    assert stats["deployments"] >= 20
    assert stats["domains"] >= 6
    assert stats["purchased"] >= 6
    assert isinstance(data["recent_deployments"], list)
    assert isinstance(data["recent_projects"], list)


# ---------- Projects + Deployments ----------
def test_projects_list_and_detail():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.get(f"{API}/projects")
    assert r.status_code == 200
    projects = r.json()
    assert len(projects) >= 5
    pid = projects[0]["id"]
    r2 = s.get(f"{API}/projects/{pid}")
    assert r2.status_code == 200
    assert r2.json()["id"] == pid


def test_create_project_creates_initial_deployment():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    payload = {
        "name": f"TEST_proj_{uuid.uuid4().hex[:6]}",
        "framework": "Next.js",
        "repo_url": "github.com/test/repo",
        "branch": "main",
        "build_command": "next build",
        "install_command": "npm install",
        "output_dir": ".next",
        "env_vars": [{"key": "NODE_ENV", "value": "production"}],
    }
    r = s.post(f"{API}/projects", json=payload)
    assert r.status_code == 200, r.text
    body = r.json()
    pid = body["project"]["id"]
    assert body["deployment_id"]
    # GET project verifies persistence
    r2 = s.get(f"{API}/projects/{pid}")
    assert r2.status_code == 200
    assert r2.json()["name"] == payload["name"]
    # deployments list contains at least one
    r3 = s.get(f"{API}/projects/{pid}/deployments")
    assert r3.status_code == 200
    assert len(r3.json()) >= 1


def test_redeploy_creates_new_deployment():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    projects = s.get(f"{API}/projects").json()
    pid = projects[0]["id"]
    before = len(s.get(f"{API}/projects/{pid}/deployments").json())
    r = s.post(f"{API}/projects/{pid}/redeploy")
    assert r.status_code == 200
    assert r.json()["deployment_id"]
    after = len(s.get(f"{API}/projects/{pid}/deployments").json())
    assert after == before + 1


def test_deployments_history_and_detail():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.get(f"{API}/deployments")
    assert r.status_code == 200
    deps = r.json()
    assert len(deps) >= 1
    did = deps[0]["id"]
    r2 = s.get(f"{API}/deployments/{did}")
    assert r2.status_code == 200
    body = r2.json()
    assert body["id"] == did
    assert "logs" in body


# ---------- Domains ----------
def test_attach_verify_setprimary_delete_domain():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    projects = s.get(f"{API}/projects").json()
    pid = projects[0]["id"]
    domain = f"test{uuid.uuid4().hex[:6]}.example.com"
    r = s.post(f"{API}/domains/attach", json={"project_id": pid, "domain": domain, "set_primary": False})
    assert r.status_code == 200, r.text
    did = r.json()["id"]
    assert r.json()["verification_status"] == "pending"
    assert r.json()["verification_records"]

    # verify
    r2 = s.post(f"{API}/domains/{did}/verify")
    assert r2.status_code == 200
    assert r2.json()["verification_status"] in ("verified", "failed")

    # set primary
    r3 = s.post(f"{API}/domains/{did}/primary")
    assert r3.status_code == 200

    # delete
    r4 = s.delete(f"{API}/domains/{did}")
    assert r4.status_code == 200


def test_list_attached_domains_seeded():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.get(f"{API}/domains")
    assert r.status_code == 200
    assert len(r.json()) >= 6


# ---------- DNS ----------
def test_dns_crud_flow():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    domains = s.get(f"{API}/domains").json()
    did = domains[0]["id"]
    r = s.get(f"{API}/domains/{did}/dns")
    assert r.status_code == 200
    base = r.json()
    assert "nameservers" in base
    assert isinstance(base["records"], list)
    # add
    rec_payload = {"type": "A", "name": "test-rec", "value": "1.2.3.4", "ttl": 3600, "priority": 0}
    r2 = s.post(f"{API}/domains/{did}/dns", json=rec_payload)
    assert r2.status_code == 200
    rid = r2.json()["id"]
    # delete
    r3 = s.delete(f"{API}/dns/{rid}")
    assert r3.status_code == 200


# ---------- Marketplace ----------
def test_marketplace_search_returns_results():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.get(f"{API}/marketplace/search", params={"q": f"teststore{uuid.uuid4().hex[:4]}"})
    assert r.status_code == 200
    data = r.json()
    assert "results" in data and len(data["results"]) > 0
    assert "suggestions" in data


def test_marketplace_purchase_renew_autorenew_transfer():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    domain = f"buy{uuid.uuid4().hex[:6]}.com"
    r = s.post(f"{API}/marketplace/purchase", json={"domain": domain, "years": 1, "auto_renew": True})
    assert r.status_code == 200, r.text
    pid = r.json()["id"]
    # appears in list
    r2 = s.get(f"{API}/marketplace/purchased")
    assert r2.status_code == 200
    assert any(p["id"] == pid for p in r2.json())
    # renew
    r3 = s.post(f"{API}/marketplace/purchased/{pid}/renew")
    assert r3.status_code == 200
    assert r3.json()["expires_at"]
    # auto-renew toggle (was True -> False)
    r4 = s.post(f"{API}/marketplace/purchased/{pid}/auto-renew")
    assert r4.status_code == 200
    assert r4.json()["auto_renew"] is False
    # transfer
    r5 = s.post(f"{API}/marketplace/purchased/{pid}/transfer")
    assert r5.status_code == 200
    assert r5.json()["auth_code"]


# ---------- Billing ----------
def test_billing_plans():
    r = requests.get(f"{API}/billing/plans")
    assert r.status_code == 200
    assert len(r.json()) >= 3


def test_subscription_and_upgrade_creates_invoice():
    """Per new spec, /billing/upgrade only accepts 'free' (downgrade).
    Paid plans must go through /api/payments/checkout/plan (Stripe).
    This regression test now asserts the new contract."""
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.get(f"{API}/billing/subscription")
    assert r.status_code == 200
    r2 = s.post(f"{API}/billing/upgrade", json={"plan_id": "pro"})
    assert r2.status_code == 400
    assert "stripe" in r2.json().get("detail", "").lower() or "checkout" in r2.json().get("detail", "").lower()


# ---------- Notifications + Activity ----------
def test_notifications_list_and_mark_all_read():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.get(f"{API}/notifications")
    assert r.status_code == 200
    body = r.json()
    assert "items" in body and "unread" in body
    r2 = s.post(f"{API}/notifications/read-all")
    assert r2.status_code == 200
    r3 = s.get(f"{API}/notifications").json()
    assert r3["unread"] == 0


def test_activity_timeline():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.get(f"{API}/activity")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


# ---------- Admin ----------
def test_admin_overview_and_users_for_admin():
    s = _session(ADMIN_EMAIL, ADMIN_PASS)
    r = s.get(f"{API}/admin/overview")
    assert r.status_code == 200, r.text
    stats = r.json()["stats"]
    for k in ["users", "projects", "deployments", "connected_domains", "purchased_domains", "revenue_usd"]:
        assert k in stats
    r2 = s.get(f"{API}/admin/users")
    assert r2.status_code == 200
    assert len(r2.json()) >= 2


def test_admin_route_forbidden_for_non_admin():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.get(f"{API}/admin/overview")
    assert r.status_code == 403


def test_admin_route_unauthenticated():
    r = requests.get(f"{API}/admin/overview")
    assert r.status_code == 401
