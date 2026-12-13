# 02 — Architecture

## Style
**Modular monolith**: one Django project, one database, one deployment. Domains are separated into Django apps with clear boundaries.

```
Browser (React + Tailwind)
        │  HTTPS / JSON
        ▼
Django + DRF  (single process)
  ├─ accounts   ├─ sellers   ├─ catalog
  ├─ orders     ├─ payments  ├─ reviews
  └─ common (utils only)
        │
   PostgreSQL        External: Paystack, SMS (Termii), Email SMTP, Cloudinary/S3
```

## Backend modules
| App | Responsibility | Depends on |
|---|---|---|
| `accounts` | Custom user (email or phone), OTP verification, JWT, password reset | — |
| `sellers` | Seller profile, verification status, bank/payout details | accounts |
| `catalog` | Categories, listings, images, search/filter | sellers |
| `orders` | Order + items, status state machine, stock reservation | catalog, accounts |
| `payments` | Paystack init/verify/webhook, escrow ledger, payouts, refunds, disputes | orders, sellers |
| `reviews` | Ratings after completed orders | orders |
| `common` | Pagination, permissions, small helpers (no business logic) | — |

**Boundary rule:** cross-app calls go through `services.py` functions (e.g. `orders.services.mark_paid(order_id)`), not direct model manipulation.

## Folder structure
```
poultry-link/
├─ AGENTS.md  README.md  docs/
├─ backend/
│  ├─ config/            # settings (base/dev/prod), urls, wsgi
│  ├─ apps/
│  │  ├─ accounts/  sellers/  catalog/  orders/  payments/  reviews/  common/
│  │  │   each: models.py serializers.py views.py urls.py services.py permissions.py tests/
│  ├─ manage.py
│  ├─ pyproject.toml     # dependencies (managed by uv)
│  ├─ uv.lock
│  └─ .env.example
└─ frontend/
   ├─ src/
   │  ├─ api/            # axios instance + per-feature calls
   │  ├─ features/       # auth, listings, seller, cart-checkout, orders, reviews
   │  ├─ components/     # shared UI (Button, Input, Modal, Card)
   │  ├─ routes/         # route config + protected routes
   │  └─ main.tsx
   ├─ src/index.css      # Tailwind + theme colour tokens (see 07-design-system.md)
   └─ package.json
```

## Key decisions (keep simple)
| Concern | Decision | Why |
|---|---|---|
| Auth | Custom `User` with nullable unique `email` and `phone`; JWT access+refresh | Email or phone login, no sessions |
| Phone verification | 6-digit OTP, stored hashed, 10-min expiry, rate-limited | Phone login without a heavy 3rd-party flow |
| Background work | Django management commands run by cron (auto-confirm orders, expire OTPs/unpaid orders) | Avoids Celery/Redis |
| Images | Cloudinary (or S3) upload, store URL | No local media handling in prod |
| Search | PostgreSQL `icontains` + filters | Enough for v1 |
| Cart | Frontend state only; order created at checkout, single seller per order | Simpler data model |
| Notifications | Email (and SMS for key events) sent synchronously via small helper | No queue needed at this scale |
| Python tooling | uv (`pyproject.toml` + `uv.lock`) | Fast, reproducible installs; one tool for venv + deps |
| Deployment | Docker-less: Render/Railway/VPS with gunicorn + Postgres (install with `uv sync --no-dev --frozen`); React built to static host | Keep ops light |

## Security basics
- HTTPS only, `SECURE_*` settings in prod, CORS limited to frontend origin.
- Throttle login, OTP and payment-init endpoints.
- Verify Paystack webhook signature (`x-paystack-signature`, HMAC SHA512).
- Object-level permissions: users only see their own orders; sellers only edit their own listings.
