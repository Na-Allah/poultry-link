# 04 — REST API (`/api/v1/`)

Auth: `Authorization: Bearer <access_token>`. `P` = public.

## Auth (`accounts`)
| Method | Path | Notes |
|---|---|---|
| POST | `/auth/register/` P | `{full_name, email? , phone?, password}` → sends OTP/verify link |
| POST | `/auth/verify/` P | `{identifier, code}` |
| POST | `/auth/resend-otp/` P | throttled |
| POST | `/auth/login/` P | `{identifier, password}` → `{access, refresh}` (identifier = email or phone) |
| POST | `/auth/refresh/` P | |
| POST | `/auth/password/forgot/` P, `/auth/password/reset/` P | OTP based |
| GET/PATCH | `/me/` | Own profile (`full_name`, `email`, `phone`); contact changes require `current_password`, send OTP to each new contact, invalidate refresh tokens, and notify old contacts |

## Sellers
| Method | Path | Notes |
|---|---|---|
| POST | `/sellers/` | become seller (creates pending profile) |
| GET/PATCH | `/sellers/me/` | own profile + bank details |
| POST | `/sellers/me/bank-details/` | verify Nigerian account with Paystack and create payout recipient |
| GET | `/sellers/{id}/` P | public profile, rating |

## Catalog
| Method | Path | Notes |
|---|---|---|
| GET | `/categories/` P | |
| GET | `/listings/` P | filters: `category`, `state`, `min_price`, `max_price`, `q`, `seller`; ordering; pagination |
| GET | `/listings/{id}/` P | |
| POST | `/listings/` | verified seller only |
| PATCH/DELETE | `/listings/{id}/` | owner only |
| POST | `/listings/{id}/images/` | owner only |
| GET | `/sellers/me/listings/` | seller's own |

## Orders
| Method | Path | Notes |
|---|---|---|
| POST | `/orders/` | `{items:[{listing, quantity}], delivery_method, delivery_*, buyer_phone}` — single seller; returns order |
| GET | `/orders/` | buyer's orders (`?role=seller` for seller's); optional `?status=PAID` status filter |
| GET | `/orders/{id}/` | participant only |
| POST | `/orders/{id}/cancel/` | buyer, only while PENDING_PAYMENT |
| POST | `/orders/{id}/ship/` | seller, PAID → SHIPPED |
| POST | `/orders/{id}/confirm-received/` | buyer, SHIPPED → COMPLETED (triggers payout) |

## Payments
| Method | Path | Notes |
|---|---|---|
| POST | `/orders/{id}/pay/` | buyer; returns Paystack `authorization_url` + reference; phone-only accounts provide a receipt email |
| GET | `/payments/verify/?reference=` | buyer returns from Paystack; server verifies with Paystack API |
| POST | `/payments/webhook/` P | Paystack webhook; signature verified; **source of truth** |
| GET | `/payments/banks/` | authenticated; Paystack Nigerian bank list for seller setup |
| POST | `/orders/{id}/dispute/` | buyer, while SHIPPED (or within 48h after) |
| GET | `/sellers/me/payouts/` | seller's payout history |

## Reviews
| Method | Path | Notes |
|---|---|---|
| POST | `/orders/{id}/review/` | buyer, COMPLETED only, once |
| GET | `/sellers/{id}/reviews/` P | |

## Admin (Django admin in v1)
Verify sellers, suspend listings, resolve disputes (action calls `payments.services.resolve_dispute`), retry failed payouts.

## Error format
```json
{ "detail": "Human readable message", "code": "order_not_payable" }
```
Validation errors use DRF's default field-error shape.
