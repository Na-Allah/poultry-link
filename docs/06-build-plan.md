# 06 — Build plan

Complete each phase, run its tests, then move on. Do not start the next phase early.

## Phase 0 — Setup
- `cd backend && uv init --app` (or `uv init` then adjust), `uv add django djangorestframework djangorestframework-simplejwt django-filter django-cors-headers django-environ psycopg[binary] pillow`; dev: `uv add --dev pytest pytest-django factory-boy ruff black`.
- Django project `config` (`uv run django-admin startproject config .`), `apps/` package, Postgres, DRF, simplejwt, django-filter, cors-headers, `.env` via `django-environ`.
- Vite + React + TS + Tailwind, axios, react-router, react-query. Add the colour tokens from `docs/07-design-system.md` to `src/index.css` and build the base components (`Button`, `Input`, `Card`, `Badge`, `Banner`).
- **Done when:** both servers run; `/api/v1/health/` returns 200 and frontend shows it.

## Phase 1 — Accounts
- Custom User (email or phone), JWT with refresh rotation/blacklist, throttles (see `08-security.md` §2), OTP model + service (console/email backend in dev, Termii for SMS in prod), register/verify/login/refresh/forgot/reset, `/me/`.
- Frontend: Register, Verify OTP, Login (single "email or phone" field), protected routes, token refresh.
- **Done when:** a user can register with email, another with phone, verify, log in with either.

## Phase 2 — Sellers & Catalog
- SellerProfile + admin verification, categories (seeded fixture), listings + images, filters/search.
- Frontend: Home/browse with filters, listing detail, seller dashboard (create/edit listing), seller profile page.
- **Done when:** a verified seller creates a listing with images and a buyer finds it via filter and search.

## Phase 3 — Orders
- Order + items, stock reservation, state machine, ship/cancel/confirm endpoints, expire-unpaid command.
- Frontend: cart (local state), checkout form, My Orders, Seller Orders, order detail with status timeline.
- **Done when:** orders can be created and moved through states (payment stubbed with a dev-only "mark paid" admin action).

## Phase 4 — Payments
- Paystack init/verify/webhook, Payment + EscrowEntry, payouts, refunds, auto-confirm command, bank recipient setup for sellers.
- Frontend: Pay button → Paystack redirect → return page; seller bank details form; payout history.
- **Done when:** in Paystack test mode, a full order pays, ships, confirms, and creates a payout; duplicate webhooks do not double-process.

## Phase 5 — Disputes & Reviews
- Dispute open/resolve via admin action, reviews + seller rating aggregate.
- **Done when:** a disputed order can be resolved either way and a completed order can be reviewed once.

## Phase 6 — Hardening & launch
- Work through the pre-launch checklist in `docs/08-security.md` §12: throttling, `check --deploy`, CORS/HTTPS settings, `pip-audit`/`npm audit`, backups, permission tests, error pages, Terms/Privacy pages, basic logging (Sentry optional), seed data, deployment.
- **Done when:** checklist in `AGENTS.md` rules passes and a staging deploy runs a full test purchase.

## Testing minimum
- Security tests listed in `docs/08-security.md` §11 are required, written in the same phase as the feature they cover.
- `uv run pytest` with `pytest-django`; factories for User, Seller, Listing, Order.
- Must-have tests: auth by email/phone, permissions (buyer can't see others' orders), state machine transitions, webhook idempotency + signature, amount mismatch rejection, payout once-only.
