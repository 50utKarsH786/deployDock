# DeployDock v2 — Architecture

A startup-quality SaaS for deploying projects and managing custom domains, with mock service layers that are 1:1 replaceable with real providers later.

## Stack
- **Frontend:** React 19, React Router 7, TailwindCSS, lucide-react, axios — distinctive "Industrial Dock" aesthetic (Cabinet Grotesk / IBM Plex Sans / JetBrains Mono, Safety-Orange accent, flat 1px-border surfaces).
- **Backend:** FastAPI (async), Motor (async MongoDB), PyJWT, bcrypt, httpx.
- **DB:** MongoDB (collections: `users`, `projects`, `deployments`, `domains`, `dns_records`, `purchased_domains`, `subscriptions`, `invoices`, `notifications`, `activity_logs`, `password_reset_tokens`).
- **Auth:** Dual — JWT (httpOnly cookies, 1d access + 7d refresh) **and** Emergent Google session-id exchange.

## Folder layout

```
backend/
├── server.py                # FastAPI entry, lifespan seed, CORS
├── .env                     # MONGO_URL, DB_NAME, JWT_SECRET, ADMIN_*, DEMO_*, FRONTEND_URL
├── requirements.txt
└── app/
    ├── db.py                # Motor singleton
    ├── auth.py              # bcrypt + JWT + get_current_user/require_admin
    ├── schemas.py           # Pydantic input schemas
    ├── seed.py              # Pre-seeded demo data (admin + 1 user + projects/...)
    ├── routes/
    │   ├── auth.py          # /auth/register, /login, /logout, /me, /refresh, /forgot, /reset, /google/session
    │   ├── projects.py      # /projects + /deployments + /env
    │   ├── domains.py       # /domains + /dns + /marketplace
    │   └── billing.py       # /billing + /notifications + /activity + /admin
    └── services/
        └── mock_engine.py   # Mock deployment engine, reseller, DNS, SSL, billing

frontend/src/
├── App.js                   # Router + route guards
├── contexts/
│   ├── AuthContext.jsx      # Session state, login/register/logout/google flow
│   └── ThemeContext.jsx     # Dark/light theme
├── components/
│   ├── DashboardLayout.jsx  # Sidebar + Topbar
│   └── StatusBadge.jsx      # Monospace status badges (success/failed/building/...)
├── lib/{api,utils}.js       # axios w/ withCredentials, error formatter, cn()
└── pages/
    ├── Landing.jsx, Pricing.jsx, Auth.jsx
    ├── Dashboard.jsx
    ├── Projects.jsx         # ProjectsList, CreateProject, ProjectDetail, DeploymentDetail, DeploymentsHistory
    ├── Domains.jsx          # ConnectedDomains, Marketplace, Purchased, DnsManager
    ├── Account.jsx          # Billing, Notifications, Settings
    └── Admin.jsx            # AdminOverview, AdminUsers
```

## Provider-ready mock service layer

Each function in `app/services/mock_engine.py` is the seam where a real provider would be wired in:

| Mock function | Replace with |
| -------- | -------- |
| `generate_deployment_logs`, `simulate_deploy_progress` | AWS App Runner / ECS deploy + CloudWatch logs stream |
| `search_domain`, `suggest_alternatives` | Namecheap / Cloudflare Registrar / Route53Domains API |
| `simulate_verify`, `generate_verification_records` | Real DNS lookup (dnspython) + ACME challenge |
| `ssl_status_after_verify` | Let's Encrypt / ACM certificate issue & validate |
| `PLANS`, `purchase`, `renew` | Stripe Checkout + Subscriptions + Webhooks |

## Demo data (seeded on first boot)

- **Admin:** `admin@deploydock.io / Admin@DeployDock2026` — role `admin`, `business` plan
- **Demo user:** `alex@deploydock.io / Demo@DeployDock2026` — role `user`, `pro` plan, persona "Aria Chen"
  - 5 realistic projects (Nimbus Storefront, Pulse Analytics, Lumen Docs, Cargo API, Atlas Landing)
  - ~25 deployments across success/failed/building states with full mock log lines
  - 6 connected domains in various verification + SSL states
  - 6 purchased domains (incl. one expiring in 30 days for UX testing)
  - 6 invoices, 6 notifications (mix of read/unread), 8 activity-log entries

## Key flows implemented end-to-end

1. **Deploy flow:** Create project → backend creates initial deployment → async task transitions building→success/failed → notification queued
2. **Custom domain flow:** Attach → DNS records shown → Verify (mock 85% success) → SSL state transitions to validating/active → Set primary
3. **Purchase flow:** Search → buy → invoice created → appears in Purchased → renew / toggle auto-renew / transfer
4. **DNS management:** Pick a domain → add/edit/delete A/AAAA/CNAME/TXT/MX with copy-to-clipboard
5. **Billing:** View plan → upgrade/downgrade → invoice trail
6. **Admin:** Overview metrics + user table + audit log + expiring-domain panel

## Environment

```
MONGO_URL, DB_NAME, JWT_SECRET, ADMIN_EMAIL, ADMIN_PASSWORD,
DEMO_USER_EMAIL, DEMO_USER_PASSWORD, FRONTEND_URL
```

## API design notes

- All routes are namespaced under `/api`.
- Auth uses **httpOnly cookies** with `SameSite=None; Secure` so the React app on the preview origin can call the API with `withCredentials: true`.
- Admin endpoints sit under `/api/admin/*` and use the `require_admin` dependency.
- IDs are UUIDv4 strings stored on a `id` field (not `_id`) so the API never leaks ObjectIds.
