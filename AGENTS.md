# AGENTS.md — Rules for the coding agent

Read this file first, then the files in `docs/` in numeric order (including `07-design-system.md` before any UI work) before writing code.

## Project
**Poultry Link**: a marketplace where farmers sell poultry (live birds, eggs) and feeds directly to buyers, with secured (escrow-style) payment.

## Stack (fixed — do not substitute)
- Backend: Django + Django REST Framework, PostgreSQL
- Python tooling: **uv** (see "Python / uv" below)
- Frontend: React (Vite, TypeScript) + Tailwind CSS
- Auth: email OR phone number (JWT via `djangorestframework-simplejwt`)
- Payments: Paystack (see `docs/05-payments.md`)

## Hard rules
1. **Modular monolith.** One Django project, one deployable. Each domain is a Django app under `apps/`. Apps talk to each other through the other app's `services.py` — never by importing its models inside views or serializers of another app.
2. **Do not over-engineer.** No microservices, no Celery/Redis/Kafka, no GraphQL, no websockets, no custom event bus, no generic "base" abstractions until a thing is used 3+ times. If unsure, pick the simpler option and leave a `# NOTE:` comment.
3. **UUID primary keys** on all models.
4. **Business logic lives in `services.py`**, not in views or serializers. Views are thin.
5. **Money** is `DecimalField(max_digits=12, decimal_places=2)`, currency NGN only (v1).
6. **Never trust the client for payment status.** Only a verified Paystack webhook marks an order paid.
7. Every endpoint has permission classes set explicitly. Default is `IsAuthenticated`.
8. Write at least one test per service function and per endpoint (happy path + one failure).
9. Work in small steps following `docs/06-build-plan.md`. Finish and test one phase before starting the next.
10. Secrets only via environment variables (`.env`, never committed). Never ask for or use live payment keys.
11. **Follow `docs/08-security.md`.** Security rules there are mandatory, not optional: explicit serializer `fields` (no `__all__`), scoped querysets, server-computed totals, throttles on login/OTP/payment, and the security tests listed in section 11.

## Python / uv
- Dependencies are managed with **uv** only. No `pip install`, no `requirements.txt`, no manual `venv`.
- Add packages: `uv add <pkg>`; dev-only: `uv add --dev <pkg>` (pytest, pytest-django, ruff, black, factory-boy).
- Run anything through uv: `uv run python manage.py ...`, `uv run pytest`, `uv run ruff check .`
- Commit `pyproject.toml` and `uv.lock`. Never edit `uv.lock` by hand.
- The dev machine is Windows: use cross-platform commands in docs and scripts (avoid bash-only syntax in anything the developer must run).

## Conventions
- Python: black + ruff. Django apps singular-noun-plural as in `docs/02-architecture.md`.
- API prefix `/api/v1/`. JSON, snake_case.
- React: function components, feature folders, `axios` instance with token refresh, `react-router`, `@tanstack/react-query` for server state. No Redux.
- Tailwind only; no component library in v1. **Follow `docs/07-design-system.md`**: use the named colour tokens (`bg-primary`, `text-ink`, ...), never raw hex or default Tailwind colours.
- Commits: one logical change each, message in imperative mood.

## Out of scope for v1
Chat/messaging, delivery tracking, auctions, multi-currency, mobile app, admin analytics dashboards, push notifications, recommendation engine.
