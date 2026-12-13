# 03 — Database design

All PKs are UUID. All models have `created_at`, `updated_at`.

## accounts
**User** (custom `AbstractBaseUser`)
- `id`, `email` (unique, null), `phone` (unique, null, E.164 e.g. +234...), `full_name`
- `is_email_verified`, `is_phone_verified`, `is_active`, `is_staff`
- Constraint: at least one of `email` / `phone` must be set.
- `USERNAME_FIELD = "identifier"` handled in a custom auth backend that accepts either.

**OTP**
- `id`, `user` FK, `channel` (email|phone), `code_hash`, `purpose` (verify|reset), `expires_at`, `used_at`, `attempts`

## sellers
**SellerProfile**
- `id`, `user` OneToOne, `farm_name`, `description`, `state`, `lga`, `address`, `phone`
- `status` (pending|verified|suspended)
- `rating_avg`, `rating_count` (denormalised, updated by reviews service)
- `bank_name`, `bank_code`, `account_number`, `account_name`, `paystack_recipient_code` (for payouts)

## catalog
**Category**: `id`, `name`, `slug`, `parent` FK (null) — e.g. Live Birds > Broilers

**Listing**
- `id`, `seller` FK, `category` FK, `title`, `description`
- `price` Decimal, `unit` (bird|crate|bag|kg|dozen), `quantity_available` int
- `min_order_qty` int default 1, `breed`/`age_weeks` (nullable, for birds)
- `state`, `lga` (pickup/delivery origin)
- `status` (draft|active|paused|sold_out)
- Index: (`status`, `category`), (`state`)

**ListingImage**: `id`, `listing` FK, `url`, `position`

## orders
**Order**
- `id`, `reference` (short human code, unique), `buyer` FK, `seller` FK (SellerProfile)
- `status` (see state machine), `subtotal`, `platform_fee`, `total`
- `delivery_method` (pickup|seller_delivery), `delivery_address`, `delivery_state`, `delivery_lga`, `buyer_phone`
- `paid_at`, `shipped_at`, `delivered_confirmed_at`, `auto_confirm_at`

**OrderItem**: `id`, `order` FK, `listing` FK, `title_snapshot`, `unit_price`, `quantity`, `line_total`

### Order status state machine
```
PENDING_PAYMENT ─pay verified→ PAID ─seller marks→ SHIPPED ─buyer confirms / auto 72h→ COMPLETED
      │                          │                     │
      └─expire/cancel→ CANCELLED └─seller cancels→ REFUNDED     └─dispute→ DISPUTED → COMPLETED | REFUNDED
```
Transitions only via `orders.services`.

## payments
**Payment**: `id`, `order` OneToOne, `provider` ("paystack"), `provider_reference` (unique), `customer_email`, `amount`, `status` (pending|success|failed), `raw_payload` JSON, `paid_at`

**EscrowEntry** (simple ledger, append-only)
- `id`, `order` FK, `type` (HOLD|RELEASE|REFUND|FEE), `amount`, `note`, `created_at`

**Payout**: `id`, `order` FK, `seller` FK, `amount`, `status` (pending|success|failed), `provider_reference`, `failure_reason`

**Dispute**: `id`, `order` OneToOne, `opened_by` FK, `reason`, `status` (open|resolved), `resolution` (release_to_seller|refund_buyer), `admin_note`, `resolved_by` FK, `resolved_at`

**WebhookEvent**: `id`, `event_id` (unique), `type`, `payload` JSON, `processed_at` — for idempotency.

## reviews
**Review**: `id`, `order` OneToOne, `buyer` FK, `seller` FK, `rating` (1–5), `comment`

## Notes
- Snapshot title/price on `OrderItem` so later listing edits don't change history.
- Decrement `quantity_available` when order is created (reserve); restore if cancelled/expired.
