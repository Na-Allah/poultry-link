import hashlib
import hmac
import json
import logging
import secrets
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order
from apps.orders.services import OrderValidationError, mark_paid, mark_refunded
from apps.payments.models import (
    Dispute,
    EscrowEntry,
    Payment,
    Payout,
    WebhookEvent,
)
from apps.sellers.models import SellerProfile
from apps.sellers.services import (
    get_seller_bank_setup_data,
    update_seller_bank_details,
)

logger = logging.getLogger(__name__)
PAYSTACK_API_URL = "https://api.paystack.co"


class PaymentError(ValueError):
    pass


class PaystackError(PaymentError):
    pass


def open_dispute(order_id, *, buyer_id, reason):
    reason = reason.strip()
    if not reason:
        raise PaymentError("A dispute reason is required.")
    if len(reason) > 1000:
        raise PaymentError("The dispute reason is too long.")

    with transaction.atomic():
        order = (
            Order.objects.select_for_update()
            .filter(id=order_id, buyer_id=buyer_id)
            .first()
        )
        if order is None:
            raise PaymentError("Order not found.")
        if order.status != Order.STATUS_SHIPPED:
            raise PaymentError("Disputes can only be opened while an order is shipped.")
        if hasattr(order, "dispute"):
            raise PaymentError("This order already has a dispute.")

        order.status = Order.STATUS_DISPUTED
        order.auto_confirm_at = None
        order.save(update_fields=["status", "auto_confirm_at", "updated_at"])
        dispute = Dispute.objects.create(
            order=order,
            opened_by_id=buyer_id,
            reason=reason,
        )
    return dispute


def resolve_dispute(dispute_id, *, resolution, admin_note, resolved_by):
    if resolution not in (
        Dispute.RESOLUTION_RELEASE,
        Dispute.RESOLUTION_REFUND,
    ):
        raise PaymentError("Choose a valid dispute resolution.")

    with transaction.atomic():
        dispute = (
            Dispute.objects.select_for_update()
            .select_related("order")
            .get(id=dispute_id)
        )
        if dispute.status == Dispute.STATUS_RESOLVED:
            return dispute

        dispute.status = Dispute.STATUS_RESOLVED
        dispute.resolution = resolution
        dispute.admin_note = admin_note.strip()
        dispute.resolved_by = resolved_by
        dispute.resolved_at = timezone.now()
        dispute.save(
            update_fields=[
                "status",
                "resolution",
                "admin_note",
                "resolved_by",
                "resolved_at",
                "updated_at",
            ]
        )

        if resolution == Dispute.RESOLUTION_RELEASE:
            from apps.orders.services import complete_disputed_order

            complete_disputed_order(dispute.order_id)
            release_to_seller(dispute.order_id)
        else:
            refund_buyer(dispute.order_id)
    dispute.refresh_from_db()
    return dispute


def _paystack_request(path, *, method="GET", data=None):
    secret_key = settings.PAYSTACK_SECRET_KEY
    if not secret_key:
        raise PaystackError("Paystack is not configured.")

    url = f"{PAYSTACK_API_URL}{path}"
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
    request = Request(
        url,
        data=body,
        method=method,
        headers={
            "Authorization": f"Bearer {secret_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "PoultryLink/1.0",
        },
    )
    try:
        with urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        try:
            error_payload = json.loads(exc.read().decode("utf-8"))
        except UnicodeDecodeError, ValueError:
            error_payload = {}
        message = (
            error_payload.get("message") if isinstance(error_payload, dict) else None
        )
        if isinstance(message, str) and message.strip():
            raise PaystackError(
                f"Paystack rejected the request: {message.strip()}"
            ) from exc
        raise PaystackError(f"Paystack request failed with HTTP {exc.code}.") from exc
    except (URLError, TimeoutError, ValueError) as exc:
        raise PaystackError("Could not complete the Paystack request.") from exc

    if not isinstance(result, dict) or not result.get("status"):
        message = result.get("message") if isinstance(result, dict) else None
        if isinstance(message, str) and message.strip():
            raise PaystackError(f"Paystack rejected the request: {message.strip()}")
        raise PaystackError("Paystack rejected the request.")
    return result.get("data")


def initialize_payment(order_id, *, buyer_id, customer_email=""):
    failure = None
    authorization_url = None
    reference = None
    with transaction.atomic():
        order = Order.objects.select_for_update().get(
            id=order_id,
            buyer_id=buyer_id,
        )
        if order.status != Order.STATUS_PENDING_PAYMENT:
            raise PaymentError("This order is not awaiting payment.")

        payment = Payment.objects.filter(order=order).first()
        if payment and payment.status == Payment.STATUS_SUCCESS:
            raise PaymentError("This order has already been paid.")
        email = (
            order.buyer.email
            or customer_email
            or (payment.customer_email if payment else "")
        )
        if not email:
            raise PaymentError("An email address is required to pay with Paystack.")
        if (
            payment
            and payment.status == Payment.STATUS_PENDING
            and payment.raw_payload.get("authorization_url")
        ):
            return {
                "authorization_url": payment.raw_payload["authorization_url"],
                "reference": payment.provider_reference,
            }

        reference = f"PL-{secrets.token_hex(12).upper()}"
        if payment is None:
            payment = Payment.objects.create(
                order=order,
                provider_reference=reference,
                customer_email=email,
                amount=order.total,
            )
        else:
            payment.provider_reference = reference
            payment.customer_email = email
            payment.amount = order.total
            payment.status = Payment.STATUS_PENDING
            payment.raw_payload = {}
            payment.paid_at = None
            payment.save(
                update_fields=[
                    "provider_reference",
                    "customer_email",
                    "amount",
                    "status",
                    "raw_payload",
                    "paid_at",
                    "updated_at",
                ]
            )

        try:
            data = _paystack_request(
                "/transaction/initialize",
                method="POST",
                data={
                    "email": email,
                    "amount": int(order.total * 100),
                    "currency": "NGN",
                    "reference": reference,
                    "callback_url": f"{settings.FRONTEND_URL.rstrip('/')}/payments/return",
                    "metadata": {"order_id": str(order.id)},
                },
            )
            authorization_url = data.get("authorization_url") if data else None
            if not authorization_url:
                raise PaystackError("Paystack did not return a payment URL.")
            payment.raw_payload = {"authorization_url": authorization_url}
            payment.save(update_fields=["raw_payload", "updated_at"])
        except PaystackError as exc:
            payment.status = Payment.STATUS_FAILED
            payment.save(update_fields=["status", "updated_at"])
            failure = exc

    if failure:
        raise failure
    return {"authorization_url": authorization_url, "reference": reference}


def _verify_paystack_transaction(reference):
    return _paystack_request(
        f"/transaction/verify/{quote(reference, safe='')}",
    )


def confirm_payment(reference):
    data = _verify_paystack_transaction(reference)
    if not data or data.get("status") != "success":
        if data and data.get("status") == "failed":
            mark_payment_failed(reference, "Paystack reported a failed transaction.")
        raise PaymentError("Payment has not been confirmed by Paystack.")

    with transaction.atomic():
        payment = (
            Payment.objects.select_for_update()
            .select_related("order")
            .filter(provider_reference=reference)
            .first()
        )
        if payment is None:
            raise PaymentError("Payment reference was not found.")
        order = Order.objects.select_for_update().get(id=payment.order_id)
        if data.get("reference") != reference:
            raise PaymentError("Paystack returned a different payment reference.")
        expected_amount = int(order.total * 100)
        if data.get("amount") != expected_amount or data.get("currency") != "NGN":
            raise PaymentError("Payment amount or currency does not match the order.")
        if payment.amount != order.total:
            raise PaymentError("Payment amount does not match the order.")
        if payment.status == Payment.STATUS_SUCCESS:
            return payment

        payment.status = Payment.STATUS_SUCCESS
        payment.raw_payload = data
        payment.paid_at = timezone.now()
        payment.save(update_fields=["status", "raw_payload", "paid_at", "updated_at"])
        EscrowEntry.objects.get_or_create(
            order=order,
            type=EscrowEntry.TYPE_HOLD,
            defaults={
                "amount": order.total,
                "note": "Buyer payment held pending order completion.",
            },
        )
        try:
            mark_paid(order.id)
        except OrderValidationError as exc:
            raise PaymentError(str(exc)) from exc
        return payment


def mark_payment_failed(reference, reason=""):
    with transaction.atomic():
        payment = (
            Payment.objects.select_for_update()
            .filter(provider_reference=reference)
            .first()
        )
        if payment is None:
            raise PaymentError("Payment reference was not found.")
        if payment.status != Payment.STATUS_SUCCESS:
            payment.status = Payment.STATUS_FAILED
            payment.raw_payload = {"failure_reason": reason}
            payment.save(update_fields=["status", "raw_payload", "updated_at"])
        return payment


def list_banks():
    data = _paystack_request("/bank?" + urlencode({"country": "nigeria"}))
    if not isinstance(data, list):
        raise PaystackError("Paystack returned an invalid bank list.")
    return [
        {"name": bank["name"], "code": str(bank["code"])}
        for bank in data
        if bank.get("name") and bank.get("code") and bank.get("active", True)
    ]


def set_seller_bank_details(profile_id, *, account_number, bank_code):
    try:
        seller = get_seller_bank_setup_data(profile_id)
    except ObjectDoesNotExist as exc:
        raise PaymentError("Seller profile was not found.") from exc
    if seller["status"] != "verified":
        raise PaymentError("Only verified sellers can add payout bank details.")

    bank = next(
        (bank for bank in list_banks() if bank["code"] == bank_code),
        None,
    )
    if bank is None:
        raise PaymentError("Select a valid bank.")

    resolved = _paystack_request(
        "/bank/resolve?"
        + urlencode({"account_number": account_number, "bank_code": bank_code})
    )
    account_name = (resolved or {}).get("account_name", "").strip()
    expected_name = " ".join(seller["full_name"].casefold().split())
    resolved_name = " ".join(account_name.casefold().split())
    if not account_name or resolved_name != expected_name:
        raise PaymentError("The bank account name must match your verified name.")

    recipient = _paystack_request(
        "/transferrecipient",
        method="POST",
        data={
            "type": "nuban",
            "name": account_name,
            "account_number": account_number,
            "bank_code": bank_code,
            "currency": "NGN",
            "description": f"Poultry Link payout for {seller['farm_name']}",
        },
    )
    recipient_code = (recipient or {}).get("recipient_code")
    if not recipient_code:
        raise PaystackError("Paystack did not create a payout recipient.")

    try:
        return update_seller_bank_details(
            profile_id,
            bank_name=bank["name"],
            bank_code=bank_code,
            account_number=account_number,
            account_name=account_name,
            paystack_recipient_code=recipient_code,
        )
    except (ObjectDoesNotExist, ValueError) as exc:
        raise PaymentError(str(exc)) from exc


def release_to_seller(order_id):
    with transaction.atomic():
        order = (
            Order.objects.select_for_update().select_related("seller").get(id=order_id)
        )
        if order.status != Order.STATUS_COMPLETED:
            raise PaymentError("Only completed orders can be paid out.")
        payment = Payment.objects.filter(
            order=order,
            status=Payment.STATUS_SUCCESS,
        ).first()
        if payment is None:
            raise PaymentError("A verified payment is required before payout.")
        payout, _ = Payout.objects.get_or_create(
            order=order,
            defaults={
                "seller": order.seller,
                "amount": order.total - order.platform_fee,
            },
        )
        if payout.status == Payout.STATUS_SUCCESS:
            return payout
        if payout.status == Payout.STATUS_PENDING and payout.provider_reference:
            return payout
        if (
            order.seller.status != SellerProfile.STATUS_VERIFIED
            or not order.seller.paystack_recipient_code
        ):
            return payout
        payout_id = payout.id
    return _initiate_payout(payout_id)


def _initiate_payout(payout_id):
    with transaction.atomic():
        payout = (
            Payout.objects.select_for_update()
            .select_related("seller")
            .get(id=payout_id)
        )
        if payout.status == Payout.STATUS_SUCCESS:
            return payout
        if payout.status == Payout.STATUS_PENDING and payout.provider_reference:
            return payout
        if (
            payout.seller.status != SellerProfile.STATUS_VERIFIED
            or not payout.seller.paystack_recipient_code
        ):
            return payout
        reference = f"PL-TR-{secrets.token_hex(10).upper()}"
        payout.status = Payout.STATUS_PENDING
        payout.provider_reference = reference
        payout.failure_reason = ""
        payout.save(
            update_fields=[
                "status",
                "provider_reference",
                "failure_reason",
                "updated_at",
            ]
        )

    try:
        _paystack_request(
            "/transfer",
            method="POST",
            data={
                "source": "balance",
                "amount": int(payout.amount * 100),
                "recipient": payout.seller.paystack_recipient_code,
                "reference": reference,
                "reason": f"Poultry Link order {payout.order.reference}",
            },
        )
    except PaystackError as exc:
        with transaction.atomic():
            payout = Payout.objects.select_for_update().get(id=payout_id)
            if payout.provider_reference == reference:
                payout.status = Payout.STATUS_FAILED
                payout.failure_reason = str(exc)[:255]
                payout.save(update_fields=["status", "failure_reason", "updated_at"])
        logger.exception("Paystack transfer initiation failed for payout %s", payout_id)
    return Payout.objects.get(id=payout_id)


def retry_pending_payouts():
    payout_ids = list(
        Payout.objects.filter(status=Payout.STATUS_FAILED).values_list("id", flat=True)
    )
    payout_ids.extend(
        Payout.objects.filter(
            status=Payout.STATUS_PENDING,
            provider_reference__isnull=True,
            seller__paystack_recipient_code__gt="",
            seller__status=SellerProfile.STATUS_VERIFIED,
        ).values_list("id", flat=True)
    )
    for payout_id in payout_ids:
        _initiate_payout(payout_id)
    return len(payout_ids)


def retry_payout(payout_id):
    with transaction.atomic():
        payout = Payout.objects.select_for_update().get(id=payout_id)
        if payout.status == Payout.STATUS_SUCCESS:
            return payout
        if payout.status == Payout.STATUS_PENDING and payout.provider_reference:
            raise PaymentError("This payout is already being processed.")
    return _initiate_payout(payout_id)


def refund_buyer(order_id):
    with transaction.atomic():
        order = Order.objects.select_for_update().get(id=order_id)
        existing_refund = EscrowEntry.objects.filter(
            order=order,
            type=EscrowEntry.TYPE_REFUND,
        ).first()
        if existing_refund:
            return order
        if order.status not in (
            Order.STATUS_PAID,
            Order.STATUS_SHIPPED,
            Order.STATUS_DISPUTED,
            Order.STATUS_COMPLETED,
        ):
            raise PaymentError("This order cannot be refunded.")

        payment = Payment.objects.filter(
            order=order,
            status=Payment.STATUS_SUCCESS,
        ).first()
        if payment is None:
            raise PaymentError("A verified payment is required before refund.")
        payout = Payout.objects.filter(order=order).first()
        if payout and (
            payout.status == Payout.STATUS_SUCCESS
            or (payout.status == Payout.STATUS_PENDING and payout.provider_reference)
        ):
            raise PaymentError("A payout is already being processed for this order.")

        _paystack_request(
            "/refund",
            method="POST",
            data={
                "transaction": payment.provider_reference,
                "amount": int(payment.amount * 100),
            },
        )
        EscrowEntry.objects.create(
            order=order,
            type=EscrowEntry.TYPE_REFUND,
            amount=payment.amount,
            note="Refund requested from Paystack.",
        )
        if payout:
            payout.status = Payout.STATUS_FAILED
            payout.failure_reason = "Order refunded."
            payout.save(update_fields=["status", "failure_reason", "updated_at"])
        try:
            return mark_refunded(order.id)
        except OrderValidationError as exc:
            raise PaymentError(str(exc)) from exc


def _process_transfer_event(event_type, data):
    reference = data.get("reference")
    if not reference:
        raise PaymentError("Transfer webhook has no reference.")
    payout = (
        Payout.objects.select_for_update()
        .select_related("order")
        .filter(provider_reference=reference)
        .first()
    )
    if payout is None:
        raise PaymentError("Payout reference was not found.")
    if data.get("amount") != int(payout.amount * 100):
        raise PaymentError("Transfer amount does not match the payout.")
    if data.get("currency") != "NGN":
        raise PaymentError("Transfer currency does not match the payout.")

    if event_type == "transfer.success":
        payout.status = Payout.STATUS_SUCCESS
        payout.failure_reason = ""
        payout.save(update_fields=["status", "failure_reason", "updated_at"])
        EscrowEntry.objects.get_or_create(
            order=payout.order,
            type=EscrowEntry.TYPE_FEE,
            defaults={
                "amount": payout.order.platform_fee,
                "note": "Platform fee deducted from seller payout.",
            },
        )
        EscrowEntry.objects.get_or_create(
            order=payout.order,
            type=EscrowEntry.TYPE_RELEASE,
            defaults={
                "amount": payout.amount,
                "note": "Seller payout completed.",
            },
        )
    elif event_type == "transfer.failed":
        payout.status = Payout.STATUS_FAILED
        payout.failure_reason = str(data.get("reason") or "Paystack transfer failed.")[
            :255
        ]
        payout.save(update_fields=["status", "failure_reason", "updated_at"])
    return payout


def process_paystack_webhook(event_id, event_type, payload):
    with transaction.atomic():
        event, created = WebhookEvent.objects.get_or_create(
            event_id=event_id,
            defaults={"type": event_type, "payload": payload},
        )
        if not created and event.processed_at:
            return False

        data = payload.get("data") or {}
        if event_type == "charge.success":
            reference = data.get("reference")
            if not reference:
                raise PaymentError("Payment webhook has no reference.")
            confirm_payment(reference)
        elif event_type == "charge.failed":
            reference = data.get("reference")
            if not reference:
                raise PaymentError("Payment webhook has no reference.")
            mark_payment_failed(reference, "Paystack reported a failed transaction.")
        elif event_type in ("transfer.success", "transfer.failed"):
            _process_transfer_event(event_type, data)

        event.processed_at = timezone.now()
        event.save(update_fields=["processed_at"])
        return True


def verify_webhook_signature(raw_body, signature):
    secret_key = settings.PAYSTACK_SECRET_KEY
    if not secret_key or not signature:
        return False
    expected = hmac.new(
        secret_key.encode("utf-8"),
        raw_body,
        hashlib.sha512,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
