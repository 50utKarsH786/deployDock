# DeployDock v2 — PRD

## Original problem statement
Upgrade DeployDock from MVP to startup-quality SaaS supporting project deployments + custom domain connection + domain marketplace + DNS + SSL + billing + admin — with mocked integrations but production-style architecture, ready for later wiring to a real reseller API + AWS deployment.

## Personas
- **Indie hacker / freelancer:** ships side-projects, owns 5–20 domains, wants one console.
- **Small team (3–10 people):** needs preview deploys, audit log, SSO ready.
- **Student / hobbyist:** Free tier user; deploys experiments.
- **Admin/operator:** monitors platform health, expiring domains, revenue.

## Core requirements (static)
- Dual auth (JWT custom + Emergent Google), protected routes, role-based admin
- Project deploy: repo connect, framework picker, env vars, build/output config, logs, redeploy, rollback
- Custom domain: attach, DNS instructions, TXT/CNAME verify, SSL states, set primary, subdomains
- Marketplace: search across 10+ TLDs, suggestions, mock checkout, purchased list, renew, auto-renew, transfer
- DNS manager: A/AAAA/CNAME/TXT/MX add/edit/delete, nameservers, copy-to-clipboard
- Billing: free/pro/business plans w/ limits, upgrade/downgrade, invoice list
- Admin: platform stats, user table, audit log, failed deploys, expiring domains, revenue
- Notifications + activity timeline
- Light/dark theme, responsive, polished badges/tables/modals

## Implemented (2026-06-15)
- FastAPI backend with modular routes/services/schemas, full mock service layer
- 11 MongoDB collections, indexes, seeded demo data (admin + Aria Chen + 5 projects + 25 deployments + domains + invoices + activity)
- All 8 modules wired end-to-end with httpOnly-cookie JWT auth + Emergent Google OAuth route
- "Industrial Dock" UI: Cabinet Grotesk + IBM Plex Sans + JetBrains Mono, Safety-Orange accent, flat 1px borders, terminal-style log viewer
- 20 pages live: landing, pricing, login, signup, forgot, dashboard, projects (list/new/detail), deployments (history/detail), domains, marketplace, purchased, dns, billing, notifications, settings, admin overview + admin users, auth callback
- Test report iteration_1.json: backend 28/28 pass, frontend ~95% pass, no critical issues

## Backlog (P1)
- Real Stripe payment integration (replace `mock_engine.PLANS` purchase/renewal)
- Real domain reseller API integration (Namecheap or Route53Domains)
- AWS App Runner / ECS deployment hook for real builds
- Email delivery for password reset + domain expiry (SendGrid/Resend)
- Webhook receivers for build status from real CI

## Backlog (P2)
- Team workspaces + invites
- 2FA / SSO
- Per-deployment env var overrides
- Branch deployments / PR previews
- Custom build images, Docker support
- DNSSEC management (currently placeholder)

## Update — Stripe + INR pricing (2026-06-15)
- **Pricing rebuilt for Indian market (INR)**: Free ₹0 (5 projects) / Pro ₹699/mo (₹6,710/yr) / Business ₹2,499/mo (₹23,990/yr) — yearly is 20% off.
- **Real Stripe billing integration** via emergentintegrations (sk_test_emergent test key):
  - `POST /api/payments/checkout/plan` → subscription checkout (monthly or yearly)
  - `POST /api/payments/checkout/domain` → one-time domain purchase checkout
  - `GET  /api/payments/checkout/status/:session_id` → polling, idempotent side-effect application
  - `POST /api/webhook/stripe` → webhook handler (graceful 400 on bad signature)
  - `payment_transactions` collection added; `_apply_paid` is idempotent via `applied` flag
- **Frontend**: Billing page with monthly/yearly toggle, Stripe redirect, polling success page; Marketplace Buy → Stripe; Landing + Pricing pages show INR pricing.
- **Test status**: iter_2 → backend 40/40 pass, frontend 100% after Landing.jsx pricing fix.
