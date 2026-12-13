# 05 — Secured payments (escrow-style)

## Provider
**Paystack** (NGN: cards, bank transfer, USSD). Funds are collected into the platform's Paystack account, held, then paid out to the seller's bank via Paystack Transfers. "Escrow" here is a **ledger + rules**, not a licensed escrow product — state this in the Terms of Service.

## Flow
1. Buyer creates order → `PENDING_PAYMENT`, stock reserved.
2. `POST /orders/{id}/pay/` → server calls Paystack *Initialize Transaction* (amount = `total`, `reference` = unique, metadata = order id) → returns `authorization_url`.
3. Buyer pays on Paystack. Two confirmations arrive:
   - Buyer redirect → `/payments/verify/` (UX only; also verifies server-side).
   - **Webhook `charge.success`** (authoritative).
4. `payments.services.confirm_payment(reference)` (idempotent):
   - verify with Paystack *Verify* API; check `status == success`, amount and currency match order total.
   - create `Payment(success)`, `EscrowEntry(HOLD, total)`, call `orders.services.mark_paid()`.
   - notify seller.
5. Seller ships → `SHIPPED`; `auto_confirm_at = now + 72h`.
6. Buyer confirms (or cron auto-confirms) → `COMPLETED` →
   `payments.services.release_to_seller(order)`:
   - `EscrowEntry(FEE, platform_fee)`, `EscrowEntry(RELEASE, total - fee)`
   - Create `Payout`, call Paystack *Transfer* to seller's recipient code.
   - Transfer result via webhook `transfer.success` / `transfer.failed`; failed payouts stay `failed` for admin retry.
7. Seller cancels after paid, or dispute resolved for buyer → `refund_buyer(order)` via Paystack *Refund* API, `EscrowEntry(REFUND)`.

## Platform fee
Configurable `PLATFORM_FEE_PERCENT` in settings (default 5%). Paid by seller (deducted from payout).

## Disputes
- Buyer opens a dispute before confirming (order → `DISPUTED`, auto-confirm stops).
- Admin reviews reason (+ any evidence by phone/WhatsApp in v1), picks `release_to_seller` or `refund_buyer` in Django admin.
- Resolution calls the matching service; order becomes `COMPLETED` or `REFUNDED`.

## Safety rules (must implement)
- Webhook: verify HMAC-SHA512 signature; store `WebhookEvent.event_id`; ignore duplicates.
- Never mark paid from the frontend redirect alone without server-side Verify.
- Check amount/currency equality; unique `provider_reference`.
- Wrap state changes in `transaction.atomic()` with `select_for_update()` on the order.
- Only one payout per order (unique constraint + status check).
- Seller must be `verified` and have a bank recipient before they can receive payout; if missing, payout stays `pending`.
- Log every money movement in `EscrowEntry`; never edit or delete entries.

## Cron commands (no Celery)
```
python manage.py auto_confirm_orders      # every hour: SHIPPED past auto_confirm_at → complete + payout
python manage.py expire_unpaid_orders     # every 15 min: PENDING_PAYMENT older than 30 min → cancel, restore stock
python manage.py retry_pending_payouts    # every hour
```

## Env vars
`PAYSTACK_SECRET_KEY`, `PAYSTACK_PUBLIC_KEY`, `PLATFORM_FEE_PERCENT`, `FRONTEND_URL`
