# 08 — Security

Pragmatic security for a modular monolith handling money. Everything here is required for v1 unless marked *later*. Don't add heavy infrastructure (WAF, SIEM, vaults); use Django/DRF built-ins and the provider's protections.

## 1. Main threats
| Threat | Example | Main defence |
|---|---|---|
| Account takeover | Brute-forced password, OTP guessing, SIM-swap | Throttling, OTP limits, strong password rules, notify on change |
| Payment fraud | Fake "paid" callback, amount tampering, double payout | Webhook signature + server-side verify, amount check, idempotency, `select_for_update` |
| Broken access control | Buyer reads another buyer's order, seller edits another's listing | Object-level permissions + tests |
| Fake sellers / scams | Seller takes payment and never ships; fake listings | Seller verification, escrow hold, disputes, reviews, listing moderation |
| Off-platform dealing | Parties move to WhatsApp to avoid fees/escrow | Hide contact details until order is PAID; warn in UI |
| Injection / XSS / CSRF | Malicious listing description | ORM only, React escaping, JWT in header (no cookie auth) |
| Data leak | Phone numbers/addresses exposed, secrets in git | Minimal public fields, env vars, `.gitignore` |
| Abuse / DoS | Spamming OTP SMS (costs money), scraping | Rate limits per IP and per identifier |

## 2. Authentication
- Passwords: Django's `PBKDF2` (default) or Argon2 (`uv add argon2-cffi`, put first in `PASSWORD_HASHERS`). Enable all four default validators, min length 8.
- JWT (simplejwt): access token 15 min, refresh 7 days, **rotate refresh tokens and blacklist old ones** (`rest_framework_simplejwt.token_blacklist`). Logout = blacklist refresh.
- Frontend: keep access token in memory; refresh token in `localStorage` is acceptable for v1 only if CSP is strict and no third-party scripts are loaded (otherwise use an httpOnly cookie, *later*). Never log tokens.
- OTP: 6 digits from `secrets`, store **hashed**, expire in 10 min, max 5 attempts then invalidate, max 3 sends/hour per identifier, single use. Same response whether or not the account exists (no user enumeration on login, forgot-password, resend).
- Normalise phone numbers to E.164 and emails to lowercase before lookup/uniqueness checks.
- Changing password or phone/email: require current password or fresh OTP, invalidate refresh tokens, notify the old contact.
- Require verified email/phone before listing or ordering.

## 3. Authorization (access control)
- `DEFAULT_PERMISSION_CLASSES = IsAuthenticated`; public endpoints opt in with `AllowAny` explicitly.
- Querysets are scoped: `Order.objects.filter(Q(buyer=user) | Q(seller__user=user))`. Never fetch by id alone.
- Roles checked in `permissions.py`: `IsVerifiedSeller`, `IsOrderBuyer`, `IsOrderSeller`, `IsListingOwner`.
- Return **404** (not 403) for objects the user shouldn't know exist.
- Serializers use explicit `fields` lists. Never `fields = "__all__"`. Mark `status`, `price paid`, `seller`, `buyer`, `is_staff`, ratings as `read_only`. The client must never set order status or totals; the server computes totals from current listing prices.
- Django admin: only staff; enable 2FA for admin accounts *later*; use a non-default admin URL; admin actions that move money must write an audit entry.

## 4. Payments
Full flow in `05-payments.md`. Security-critical points:
- Verify webhook HMAC-SHA512 signature with `hmac.compare_digest`; reject otherwise; optionally allow-list Paystack IPs.
- Idempotent processing via `WebhookEvent.event_id` unique constraint.
- Verify with Paystack API: status, amount, currency, reference ↔ order mapping.
- Server computes `total`; never accept an amount from the client.
- `transaction.atomic()` + `select_for_update()` on order for every state transition and payout; unique constraint on `Payout.order`.
- Never store card data. Paystack handles it, so we stay out of PCI scope.
- Bank details of sellers: restrict to owner + staff; show only last 4 digits in API responses; resolve account name via Paystack before saving and require it to match the seller's verified name.
- Payout hold: first payout for a new seller waits an extra period (e.g. 24h after confirmation) *later*; manual admin review for payouts above a configurable threshold.
- Reconcile daily: management command compares Paystack transactions with our `Payment` rows and alerts on mismatches.

## 5. Marketplace trust & fraud
- Seller verification (admin): phone verified + farm name/location + ID or CAC/farm photos, reviewed in Django admin. Only `verified` sellers can publish listings.
- Hold funds until buyer confirms or 72h auto-confirm after `SHIPPED`; disputes pause the timer.
- Show contact phone/address of the other party only once the order is `PAID`.
- Listing rules: max images, image type/size limits, report-listing button (creates a `Report` row for admin), admin can suspend listing/seller.
- Rate-limit order creation per user; block ordering from own listings.
- Reviews only from completed orders, one per order.
- Keep an append-only `EscrowEntry` ledger and an `AuditLog` (who, what, when) for status changes, dispute resolutions, payout actions, seller verification.

## 6. Input, files and output
- Use the ORM or parameterised queries only; no raw SQL string formatting.
- Validate everything in serializers: quantity ≥ 1 and ≤ stock, price > 0, field lengths, choice fields.
- Never render user content as HTML (`dangerouslySetInnerHTML` is banned). Descriptions are plain text.
- Image uploads: allow JPEG/PNG/WebP only, check MIME and extension, max 5 MB, max 6 images/listing, process with Pillow (re-encode) and upload to Cloudinary/S3. Never serve uploads from the Django process in prod; strip EXIF location data.
- Pagination on all list endpoints (max page size 50) and search input length limits.

## 7. API and transport hardening
```python
# settings/prod.py
DEBUG = False
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")
SECRET_KEY = env("SECRET_KEY")
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
CORS_ALLOWED_ORIGINS = [env("FRONTEND_URL")]
CORS_ALLOW_CREDENTIALS = False
REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.AnonRateThrottle", "rest_framework.throttling.UserRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"anon": "60/min", "user": "240/min", "login": "5/min", "otp": "3/hour", "payment_init": "10/hour"},
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
}
```
- Throttle scopes `login`, `otp`, `payment_init` are applied per view (and per identifier for login/OTP, not only per IP).
- `DEBUG=False` in prod; custom 400/403/404/500 JSON handlers so stack traces never leak.
- Run `uv run python manage.py check --deploy` before each release and fix every warning.
- Frontend: strict CSP header from the static host (`default-src 'self'`; allow Paystack, Cloudinary and your API origin), no third-party script tags except ones you've reviewed.

## 8. Secrets and configuration
- All secrets in environment variables: `SECRET_KEY`, DB URL, `PAYSTACK_SECRET_KEY`, SMS/email keys, Cloudinary keys. Commit only `.env.example` with fake values; `.env` is in `.gitignore`.
- Separate Paystack **test** and **live** keys; live key only on the production server.
- Rotate any key that was ever pasted into chat, a screenshot, or a commit. **Never give the coding agent live keys.**
- Pin dependencies via `uv.lock`; run `uv run pip-audit` (add as dev dependency) and `npm audit` before releases; enable GitHub Dependabot.

## 9. Logging, monitoring, backups
- Log auth failures, permission denials, webhook signature failures, payout failures, dispute actions. **Never log** passwords, tokens, OTPs, full card/bank details, or secret keys.
- Sentry (or equivalent) for errors in prod; alert on webhook failures and failed payouts.
- Daily automated Postgres backups, retained 14+ days; do a test restore before launch.
- Least-privilege DB user for the app (no superuser). Admin and prod DB access limited to you.

## 10. Privacy (Nigeria — NDPA 2023)
- Collect only what's needed: name, phone/email, delivery address, bank details for sellers.
- Privacy Policy and Terms of Service pages (including the escrow-hold wording, dispute rules and fee) with consent at registration.
- Provide account deletion/anonymisation on request (keep order/payment records required for accounting).
- Don't expose other users' phone, email or address in public endpoints; public seller profile shows farm name, state/LGA, rating only.

## 11. Security tests (must exist)
- Buyer A cannot read/cancel/pay buyer B's order (404).
- Seller cannot edit another seller's listing; unverified seller cannot publish.
- Client cannot set `status`, `total`, `seller` via payload.
- Webhook: bad signature → 401/400; duplicate event processed once; wrong amount rejected.
- OTP: expires, 5-attempt lock, single use; login/OTP throttles trigger.
- Payout created at most once per order, even with concurrent confirm calls.
- Unauthenticated access to protected endpoints returns 401.

## 12. Pre-launch checklist
- [ ] `check --deploy` clean, `DEBUG=False`, HTTPS enforced, HSTS on
- [ ] Live keys only on prod; test keys everywhere else; no secrets in git history
- [ ] Throttles active on login, OTP, payment init
- [ ] Webhook URL set in Paystack; signature check tested with a bad signature
- [ ] Admin URL changed; only needed staff accounts exist
- [ ] Backups running and restore tested
- [ ] `pip-audit` and `npm audit` reviewed
- [ ] Terms, Privacy Policy and refund/dispute rules published
- [ ] One full test purchase on staging with live-like settings
