# Poultry Link

An online marketplace connecting poultry farmers and feed sellers with buyers, with escrow-style secured payments.

## Docs
| File | Purpose |
|---|---|
| `AGENTS.md` | Rules for the coding agent (read first) |
| `docs/01-overview.md` | Problem, users, scope, user stories |
| `docs/02-architecture.md` | Modular monolith layout and folder structure |
| `docs/03-database.md` | Data models |
| `docs/04-api.md` | REST endpoints |
| `docs/05-payments.md` | Escrow flow, Paystack, disputes |
| `docs/06-build-plan.md` | Phased build order with acceptance checks |
| `docs/07-design-system.md` | Colour palette, Tailwind tokens, component and badge styles |
| `docs/08-security.md` | Auth, access control, payment and marketplace fraud protection, hardening, checklist |

## Quick start (target)
```bash
# backend (uv)
cd backend
uv sync                          # creates .venv and installs from pyproject.toml / uv.lock
copy .env.example .env           # Windows
uv run python manage.py migrate
uv run python manage.py runserver

# frontend
cd frontend && npm install && npm run dev
```
