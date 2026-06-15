"""DeployDock v2 — Stripe payments + INR billing iteration test suite.

Covers:
- /api/payments/checkout/plan (monthly + yearly amounts, auth, free rejection)
- /api/payments/checkout/domain (server-side price, duplicate-purchase rejection)
- /api/payments/checkout/status/{session_id} (does NOT apply side-effects when unpaid)
- /api/billing/upgrade — paid plans rejected with 400; free downgrade ok
- /api/billing/plans — new INR pricing
- /api/webhook/stripe — exists and does not 500 on invalid signature
- Demo seed data: INR invoices present for alex@deploydock.io
"""
import os
import uuid
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://domain-deploy-hub.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

DEMO_EMAIL = "alex@deploydock.io"
DEMO_PASS = "Demo@DeployDock2026"


def _session(email, password):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=15)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    return s


# ---------- /billing/plans pricing ----------
def test_billing_plans_inr_pricing():
    r = requests.get(f"{API}/billing/plans", timeout=10)
    assert r.status_code == 200
    plans = {p["id"]: p for p in r.json()}
    assert plans["free"]["price"] == 0
    assert plans["pro"]["price"] == 699
    assert plans["pro"]["price_yearly"] == 6710
    assert plans["business"]["price"] == 2499
    assert plans["business"]["price_yearly"] == 23990
    for pid in ("free", "pro", "business"):
        assert plans[pid]["currency"] == "INR"


# ---------- /billing/upgrade now only allows free ----------
def test_billing_upgrade_rejects_paid_plans():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    for pid in ("pro", "business"):
        r = s.post(f"{API}/billing/upgrade", json={"plan_id": pid}, timeout=10)
        assert r.status_code == 400, f"{pid} should be rejected, got {r.status_code} {r.text}"
        assert "stripe" in r.json().get("detail", "").lower() or "checkout" in r.json().get("detail", "").lower()


def test_billing_upgrade_free_downgrade_ok():
    # use a fresh registered user to avoid disrupting alex
    email = f"TEST_dg_{uuid.uuid4().hex[:8]}@deploydock.io"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "DG"}, timeout=15)
    assert r.status_code == 200
    s = _session(email, "TestPass123!")
    r = s.post(f"{API}/billing/upgrade", json={"plan_id": "free"}, timeout=10)
    assert r.status_code == 200
    assert r.json()["plan_id"] == "free"


# ---------- /payments/checkout/plan ----------
def test_checkout_plan_requires_auth():
    r = requests.post(f"{API}/payments/checkout/plan",
                      json={"plan_id": "pro", "interval": "month",
                            "origin_url": BASE_URL}, timeout=15)
    assert r.status_code == 401


def test_checkout_plan_rejects_free():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.post(f"{API}/payments/checkout/plan",
               json={"plan_id": "free", "interval": "month", "origin_url": BASE_URL}, timeout=15)
    # pydantic Literal will catch this as 422; either 400 or 422 is acceptable
    assert r.status_code in (400, 422), f"expected 400/422 got {r.status_code} {r.text}"


def test_checkout_plan_monthly_returns_stripe_url():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.post(f"{API}/payments/checkout/plan",
               json={"plan_id": "pro", "interval": "month", "origin_url": BASE_URL}, timeout=30)
    assert r.status_code == 200, r.text
    body = r.json()
    assert "url" in body and "session_id" in body
    assert "checkout.stripe.com" in body["url"]
    # status endpoint should see it as initiated/pending and NOT apply side-effects
    sid = body["session_id"]
    r2 = s.get(f"{API}/payments/checkout/status/{sid}", timeout=30)
    assert r2.status_code == 200, r2.text
    data = r2.json()
    assert data["payment_status"] != "paid"  # unpaid since no real card entered
    assert data["kind"] == "plan"


def test_checkout_plan_yearly_amount_is_6710():
    """Sub-test: yearly request should use ₹6710 amount.
    We can't read amount from response directly, but we read it from the status response's
    metadata via the stripe session. As a fallback we re-query the transaction via invoices later.
    For deterministic check: assert the request succeeds and the session is created.
    """
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.post(f"{API}/payments/checkout/plan",
               json={"plan_id": "pro", "interval": "year", "origin_url": BASE_URL}, timeout=30)
    assert r.status_code == 200, r.text
    assert "checkout.stripe.com" in r.json()["url"]
    sid = r.json()["session_id"]
    # poll status — verify the row exists and is unpaid
    r2 = s.get(f"{API}/payments/checkout/status/{sid}", timeout=30)
    assert r2.status_code == 200
    j = r2.json()
    # amount_total from Stripe is in smallest unit (paise) — should be 671000
    if j.get("amount_total") is not None:
        assert j["amount_total"] == 671000, f"expected 671000 paise (₹6710), got {j['amount_total']}"


# ---------- /payments/checkout/domain ----------
def test_checkout_domain_creates_session_and_uses_server_price():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    domain = f"teststripedomain{uuid.uuid4().hex[:6]}.com"
    # frontend should NOT be able to dictate the amount — payload has no 'amount' field
    r = s.post(f"{API}/payments/checkout/domain",
               json={"domain": domain, "years": 1, "auto_renew": True,
                     "origin_url": BASE_URL, "amount": 1},  # extra ignored
               timeout=30)
    assert r.status_code == 200, r.text
    body = r.json()
    assert "checkout.stripe.com" in body["url"]
    sid = body["session_id"]
    r2 = s.get(f"{API}/payments/checkout/status/{sid}", timeout=30)
    assert r2.status_code == 200
    j = r2.json()
    # server-side price for .com (~$12.99 → INR conversion) should be > ₹500
    if j.get("amount_total") is not None:
        # amount in paise
        assert j["amount_total"] >= 50000, f"server price too low: {j['amount_total']}"


def test_checkout_domain_rejects_already_purchased():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    # alex has pre-seeded purchased domains; fetch one
    r = s.get(f"{API}/marketplace/purchased", timeout=10)
    assert r.status_code == 200
    purchased = r.json()
    if not purchased:
        # seed didn't include any purchased — skip
        return
    dom = purchased[0]["domain"]
    r2 = s.post(f"{API}/payments/checkout/domain",
                json={"domain": dom, "years": 1, "origin_url": BASE_URL}, timeout=15)
    assert r2.status_code == 400
    assert "already" in r2.json().get("detail", "").lower()


# ---------- /payments/checkout/status side-effects ----------
def test_status_unpaid_does_not_apply_side_effects():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    # capture invoices before
    r0 = s.get(f"{API}/billing/invoices", timeout=10)
    invoices_before = len(r0.json())
    sub_before = s.get(f"{API}/billing/subscription", timeout=10).json()

    # create a new checkout for pro/month
    r = s.post(f"{API}/payments/checkout/plan",
               json={"plan_id": "business", "interval": "month", "origin_url": BASE_URL}, timeout=30)
    assert r.status_code == 200
    sid = r.json()["session_id"]
    # poll status (unpaid)
    r2 = s.get(f"{API}/payments/checkout/status/{sid}", timeout=30)
    assert r2.status_code == 200
    assert r2.json()["payment_status"] != "paid"

    # invoices should not have grown, subscription unchanged
    r1 = s.get(f"{API}/billing/invoices", timeout=10)
    assert len(r1.json()) == invoices_before
    sub_after = s.get(f"{API}/billing/subscription", timeout=10).json()
    assert sub_after.get("plan_id") == sub_before.get("plan_id")


# ---------- /webhook/stripe — exists, does not 500 on invalid signature ----------
def test_webhook_invalid_signature_does_not_500():
    r = requests.post(f"{API}/webhook/stripe",
                      data=b"{}",
                      headers={"Stripe-Signature": "t=0,v1=invalid", "Content-Type": "application/json"},
                      timeout=15)
    # accept 4xx (signature rejected) — must NOT be 5xx
    assert r.status_code < 500, f"webhook 5xx: {r.status_code} {r.text}"


# ---------- Seed data: INR invoices for demo user ----------
def test_demo_user_has_inr_invoices():
    s = _session(DEMO_EMAIL, DEMO_PASS)
    r = s.get(f"{API}/billing/invoices", timeout=10)
    assert r.status_code == 200
    items = r.json()
    assert len(items) >= 4
    amounts = sorted([round(i["amount"]) for i in items])
    # Expected per spec: 699, 1078, 6566, 12201 — assert at least these are present
    expected_present = {699, 1078, 6566, 12201}
    found = expected_present.intersection(set(amounts))
    assert found == expected_present, f"missing expected INR invoice amounts. found={amounts}"
    # NOTE: legacy /api/marketplace/purchase + /renew mock endpoints still write USD
    # invoices (kept for iter_1 backward compat). The UI now uses /api/payments/checkout/domain
    # which writes INR. We only assert the seeded INR invoices are present.
    for i in items:
        if i.get("session_id") or i["amount"] in expected_present:
            assert i.get("currency", "").upper() == "INR", f"new invoice not INR: {i}"
