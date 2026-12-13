import hashlib
import hmac
import io
import json
from datetime import timedelta
from decimal import Decimal
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.orders.models import Order
from apps.orders.services import auto_confirm_shipped_orders
from apps.payments.models import EscrowEntry, Payment, Payout, WebhookEvent
from apps.payments.models import Dispute
from apps.payments.services import (
    PaymentError,
    PaystackError,
    confirm_payment,
    process_paystack_webhook,
    refund_buyer,
    release_to_seller,
    retry_pending_payouts,
    set_seller_bank_details,
    open_dispute,
    resolve_dispute,
)
from apps.sellers.models import SellerProfile


class PaymentTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.buyer = User.objects.create_user(
            email="buyer@example.com",
            full_name="Buyer User",
            password="StrongPass123!",
        )
        self.seller_user = User.objects.create_user(
            email="seller@example.com",
            full_name="Seller User",
            password="StrongPass123!",
        )
        self.seller = SellerProfile.objects.create(
            user=self.seller_user,
            farm_name="Green Acres",
            state="Lagos",
            lga="Ikeja",
            address="12 Farm Road",
            phone="+2348012345678",
            status=SellerProfile.STATUS_VERIFIED,
        )
        self.order = Order.objects.create(
            reference="PL-ORDER-1",
            buyer=self.buyer,
            seller=self.seller,
            subtotal=Decimal("1000.00"),
            platform_fee=Decimal("50.00"),
            total=Decimal("1000.00"),
            delivery_method=Order.DELIVERY_PICKUP,
            delivery_address="Pickup",
            delivery_state="Lagos",
            delivery_lga="Ikeja",
            buyer_phone="+2348022222222",
        )

    def create_payment(self, *, status=Payment.STATUS_PENDING, reference="PL-TEST-1"):
        return Payment.objects.create(
            order=self.order,
            provider_reference=reference,
            amount=self.order.total,
            status=status,
        )

    @override_settings(PAYSTACK_SECRET_KEY="sk_test_configured")
    def test_paystack_request_uses_application_user_agent(self):
        from apps.payments.services import _paystack_request

        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = b'{"status":true,"data":[]}'
        with patch("apps.payments.services.urlopen", return_value=response) as opener:
            _paystack_request("/bank?country=nigeria")

        request = opener.call_args.args[0]
        self.assertEqual(request.get_header("User-agent"), "PoultryLink/1.0")
        self.assertEqual(request.get_header("Accept"), "application/json")

    @override_settings(PAYSTACK_SECRET_KEY="sk_test_configured")
    def test_paystack_http_error_preserves_provider_message(self):
        from apps.payments.services import _paystack_request

        provider_error = HTTPError(
            "https://api.paystack.co/transferrecipient",
            400,
            "Bad Request",
            {},
            io.BytesIO(b'{"status":false,"message":"Transfers are not enabled"}'),
        )
        with (
            patch("apps.payments.services.urlopen", side_effect=provider_error),
            self.assertRaisesRegex(PaystackError, "Transfers are not enabled"),
        ):
            _paystack_request("/transferrecipient", method="POST", data={})

    def test_buyer_can_initialize_payment_for_their_order(self):
        self.client.force_authenticate(self.buyer)
        with patch(
            "apps.payments.services._paystack_request",
            return_value={"authorization_url": "https://paystack.test/checkout"},
        ) as paystack_request:
            response = self.client.post(f"/api/v1/orders/{self.order.id}/pay/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["authorization_url"],
            "https://paystack.test/checkout",
        )
        self.assertEqual(Payment.objects.get(order=self.order).amount, self.order.total)
        self.assertEqual(paystack_request.call_args.kwargs["data"]["amount"], 100000)

    def test_buyer_cannot_initialize_payment_for_another_order(self):
        other_buyer = User.objects.create_user(
            email="other@example.com",
            full_name="Other Buyer",
            password="StrongPass123!",
        )
        self.client.force_authenticate(other_buyer)

        response = self.client.post(f"/api/v1/orders/{self.order.id}/pay/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_phone_only_buyer_can_provide_paystack_receipt_email(self):
        phone_buyer = User.objects.create_user(
            phone="+2348011111111",
            full_name="Phone Buyer",
            password="StrongPass123!",
        )
        order = Order.objects.create(
            reference="PL-PHONE-1",
            buyer=phone_buyer,
            seller=self.seller,
            subtotal=Decimal("1000.00"),
            platform_fee=Decimal("50.00"),
            total=Decimal("1000.00"),
            delivery_method=Order.DELIVERY_PICKUP,
            delivery_address="Pickup",
            delivery_state="Lagos",
            delivery_lga="Ikeja",
            buyer_phone=phone_buyer.phone,
        )
        self.client.force_authenticate(phone_buyer)
        with patch(
            "apps.payments.services._paystack_request",
            return_value={"authorization_url": "https://paystack.test/checkout"},
        ):
            response = self.client.post(
                f"/api/v1/orders/{order.id}/pay/",
                {"email": "receipt@example.com"},
                format="json",
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            Payment.objects.get(order=order).customer_email,
            "receipt@example.com",
        )

    def test_phone_only_buyer_must_provide_paystack_receipt_email(self):
        phone_buyer = User.objects.create_user(
            phone="+2348011111111",
            full_name="Phone Buyer",
            password="StrongPass123!",
        )
        order = Order.objects.create(
            reference="PL-PHONE-2",
            buyer=phone_buyer,
            seller=self.seller,
            subtotal=Decimal("1000.00"),
            platform_fee=Decimal("50.00"),
            total=Decimal("1000.00"),
            delivery_method=Order.DELIVERY_PICKUP,
            delivery_address="Pickup",
            delivery_state="Lagos",
            delivery_lga="Ikeja",
            buyer_phone=phone_buyer.phone,
        )
        self.client.force_authenticate(phone_buyer)
        response = self.client.post(
            f"/api/v1/orders/{order.id}/pay/",
            {},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Payment.objects.filter(order=order).exists())

    def test_confirm_payment_holds_funds_and_is_idempotent(self):
        payment = self.create_payment()
        verified = {
            "reference": payment.provider_reference,
            "status": "success",
            "amount": 100000,
            "currency": "NGN",
        }
        with patch(
            "apps.payments.services._verify_paystack_transaction",
            return_value=verified,
        ):
            confirm_payment(payment.provider_reference)
            confirm_payment(payment.provider_reference)

        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, Payment.STATUS_SUCCESS)
        self.assertEqual(self.order.status, Order.STATUS_PAID)
        self.assertEqual(
            EscrowEntry.objects.filter(
                order=self.order,
                type=EscrowEntry.TYPE_HOLD,
            ).count(),
            1,
        )

    def test_confirm_payment_rejects_amount_mismatch(self):
        payment = self.create_payment()
        with (
            patch(
                "apps.payments.services._verify_paystack_transaction",
                return_value={
                    "reference": payment.provider_reference,
                    "status": "success",
                    "amount": 1,
                    "currency": "NGN",
                },
            ),
            self.assertRaises(PaymentError),
        ):
            confirm_payment(payment.provider_reference)

        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.STATUS_PENDING_PAYMENT)

    def test_payment_return_endpoint_verifies_for_order_buyer(self):
        payment = self.create_payment()
        self.client.force_authenticate(self.buyer)
        with patch(
            "apps.payments.services._verify_paystack_transaction",
            return_value={
                "reference": payment.provider_reference,
                "status": "success",
                "amount": 100000,
                "currency": "NGN",
            },
        ):
            response = self.client.get(
                "/api/v1/payments/verify/",
                {"reference": payment.provider_reference},
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["order_id"], str(self.order.id))

    def test_payment_return_endpoint_hides_another_buyers_reference(self):
        payment = self.create_payment()
        other_buyer = User.objects.create_user(
            email="other@example.com",
            full_name="Other Buyer",
            password="StrongPass123!",
        )
        self.client.force_authenticate(other_buyer)

        response = self.client.get(
            "/api/v1/payments/verify/",
            {"reference": payment.provider_reference},
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_bank_list_endpoint_returns_paystack_banks(self):
        self.client.force_authenticate(self.seller_user)
        with patch(
            "apps.payments.services._paystack_request",
            return_value=[
                {"name": "Example Bank", "code": "001", "active": True},
                {"name": "Inactive Bank", "code": "002", "active": False},
            ],
        ):
            response = self.client.get("/api/v1/payments/banks/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [{"name": "Example Bank", "code": "001"}])

    def test_bank_list_endpoint_reports_provider_unavailable(self):
        self.client.force_authenticate(self.seller_user)
        with patch(
            "apps.payments.services._paystack_request",
            side_effect=PaystackError("provider unavailable"),
        ):
            response = self.client.get("/api/v1/payments/banks/")

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

    @override_settings(PAYSTACK_SECRET_KEY="test_secret")
    def test_webhook_rejects_bad_signature(self):
        self.client.force_authenticate(None)
        response = self.client.post(
            "/api/v1/payments/webhook/",
            b'{"event":"charge.success","data":{"id":1,"reference":"PL-TEST-1"}}',
            content_type="application/json",
            HTTP_X_PAYSTACK_SIGNATURE="invalid",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(WebhookEvent.objects.count(), 0)

    @override_settings(PAYSTACK_SECRET_KEY="test_secret")
    def test_duplicate_payment_webhook_processes_once(self):
        payment = self.create_payment()
        payload = {
            "event": "charge.success",
            "data": {"id": 12345, "reference": payment.provider_reference},
        }
        raw_body = json.dumps(payload).encode("utf-8")
        signature = hmac.new(
            b"test_secret",
            raw_body,
            hashlib.sha512,
        ).hexdigest()
        verified = {
            "reference": payment.provider_reference,
            "status": "success",
            "amount": 100000,
            "currency": "NGN",
        }
        with patch(
            "apps.payments.services._verify_paystack_transaction",
            return_value=verified,
        ) as verify_transaction:
            first = self.client.post(
                "/api/v1/payments/webhook/",
                raw_body,
                content_type="application/json",
                HTTP_X_PAYSTACK_SIGNATURE=signature,
            )
            duplicate = self.client.post(
                "/api/v1/payments/webhook/",
                raw_body,
                content_type="application/json",
                HTTP_X_PAYSTACK_SIGNATURE=signature,
            )

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertFalse(first.data["duplicate"])
        self.assertEqual(duplicate.status_code, status.HTTP_200_OK)
        self.assertTrue(duplicate.data["duplicate"])
        self.assertEqual(verify_transaction.call_count, 1)
        self.assertEqual(EscrowEntry.objects.filter(order=self.order).count(), 1)

    def test_seller_bank_details_are_verified_and_masked(self):
        self.client.force_authenticate(self.seller_user)
        with patch(
            "apps.payments.services._paystack_request",
            side_effect=[
                [{"name": "Example Bank", "code": "001", "active": True}],
                {"account_name": "Seller User"},
                {"recipient_code": "RCP_test"},
            ],
        ):
            response = self.client.post(
                "/api/v1/sellers/me/bank-details/",
                {"account_number": "0123456789", "bank_code": "001"},
                format="json",
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["account_number"], "****6789")
        self.assertNotIn("0123456789", json.dumps(response.data))
        self.seller.refresh_from_db()
        self.assertEqual(self.seller.paystack_recipient_code, "RCP_test")

    def test_seller_bank_setup_rejects_name_mismatch(self):
        with (
            patch(
                "apps.payments.services._paystack_request",
                side_effect=[
                    [{"name": "Example Bank", "code": "001", "active": True}],
                    {"account_name": "Someone Else"},
                ],
            ),
            self.assertRaises(PaymentError),
        ):
            set_seller_bank_details(
                self.seller.id,
                account_number="0123456789",
                bank_code="001",
            )
        self.seller.refresh_from_db()
        self.assertFalse(self.seller.paystack_recipient_code)

    def test_seller_bank_details_endpoint_rejects_name_mismatch(self):
        self.client.force_authenticate(self.seller_user)
        with patch(
            "apps.payments.services._paystack_request",
            side_effect=[
                [{"name": "Example Bank", "code": "001", "active": True}],
                {"account_name": "Someone Else"},
            ],
        ):
            response = self.client.post(
                "/api/v1/sellers/me/bank-details/",
                {"account_number": "0123456789", "bank_code": "001"},
                format="json",
            )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_seller_payout_history_is_scoped_to_own_profile(self):
        Payout.objects.create(
            order=self.order,
            seller=self.seller,
            amount=Decimal("950.00"),
        )
        self.client.force_authenticate(self.seller_user)

        response = self.client.get("/api/v1/sellers/me/payouts/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["results"][0]["order_reference"], self.order.reference
        )

    def test_completed_order_creates_only_one_payout_and_webhook_ledger(self):
        self.order.status = Order.STATUS_COMPLETED
        self.order.save(update_fields=["status"])
        self.seller.paystack_recipient_code = "RCP_test"
        self.seller.save(update_fields=["paystack_recipient_code"])
        self.create_payment(status=Payment.STATUS_SUCCESS)

        with patch(
            "apps.payments.services._paystack_request",
            return_value={"transfer_code": "TRF_test"},
        ) as transfer_request:
            payout = release_to_seller(self.order.id)
            release_to_seller(self.order.id)

        self.assertEqual(payout.amount, Decimal("950.00"))
        self.assertEqual(transfer_request.call_count, 1)
        payload = {
            "data": {
                "reference": payout.provider_reference,
                "id": 991,
                "amount": 95000,
                "currency": "NGN",
            },
        }
        process_paystack_webhook("transfer.success:991", "transfer.success", payload)
        process_paystack_webhook("transfer.success:991", "transfer.success", payload)

        payout.refresh_from_db()
        self.assertEqual(payout.status, Payout.STATUS_SUCCESS)
        self.assertEqual(
            EscrowEntry.objects.filter(
                order=self.order,
                type__in=[EscrowEntry.TYPE_FEE, EscrowEntry.TYPE_RELEASE],
            ).count(),
            2,
        )

    def test_retry_pending_payouts_starts_when_bank_details_are_added(self):
        self.order.status = Order.STATUS_COMPLETED
        self.order.save(update_fields=["status"])
        self.create_payment(status=Payment.STATUS_SUCCESS)
        payout = release_to_seller(self.order.id)
        self.assertEqual(payout.status, Payout.STATUS_PENDING)
        self.assertIsNone(payout.provider_reference)

        self.seller.paystack_recipient_code = "RCP_test"
        self.seller.save(update_fields=["paystack_recipient_code"])
        with patch(
            "apps.payments.services._paystack_request",
            return_value={"transfer_code": "TRF_test"},
        ):
            count = retry_pending_payouts()

        payout.refresh_from_db()
        self.assertEqual(count, 1)
        self.assertEqual(payout.status, Payout.STATUS_PENDING)
        self.assertTrue(payout.provider_reference)

    def test_refund_is_requested_once(self):
        self.order.status = Order.STATUS_PAID
        self.order.save(update_fields=["status"])
        payment = self.create_payment(status=Payment.STATUS_SUCCESS)
        with patch(
            "apps.payments.services._paystack_request",
            return_value={"status": "pending"},
        ) as refund_request:
            refund_buyer(self.order.id)
            refund_buyer(self.order.id)

        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.STATUS_REFUNDED)
        self.assertEqual(refund_request.call_count, 1)
        self.assertTrue(
            EscrowEntry.objects.filter(
                order=self.order,
                type=EscrowEntry.TYPE_REFUND,
                amount=payment.amount,
            ).exists()
        )

    def test_auto_confirm_completes_order_and_creates_pending_payout(self):
        self.order.status = Order.STATUS_SHIPPED
        self.order.auto_confirm_at = timezone.now() - timedelta(minutes=1)
        self.order.save(update_fields=["status", "auto_confirm_at"])
        self.create_payment(status=Payment.STATUS_SUCCESS)

        count = auto_confirm_shipped_orders()

        self.order.refresh_from_db()
        self.assertEqual(count, 1)
        self.assertEqual(self.order.status, Order.STATUS_COMPLETED)
        self.assertEqual(
            Payout.objects.get(order=self.order).status, Payout.STATUS_PENDING
        )

    def test_buyer_can_open_dispute_and_auto_confirm_is_stopped(self):
        self.order.status = Order.STATUS_SHIPPED
        self.order.auto_confirm_at = timezone.now() + timedelta(hours=72)
        self.order.save(update_fields=["status", "auto_confirm_at"])
        self.client.force_authenticate(self.buyer)

        response = self.client.post(
            f"/api/v1/orders/{self.order.id}/dispute/",
            {"reason": "The goods did not arrive as described."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.order.refresh_from_db()
        dispute = Dispute.objects.get(order=self.order)
        self.assertEqual(dispute.reason, "The goods did not arrive as described.")
        self.assertEqual(self.order.status, Order.STATUS_DISPUTED)
        self.assertIsNone(self.order.auto_confirm_at)

    def test_buyer_cannot_open_dispute_twice(self):
        self.order.status = Order.STATUS_SHIPPED
        self.order.save(update_fields=["status"])
        dispute = open_dispute(
            self.order.id,
            buyer_id=self.buyer.id,
            reason="Initial issue",
        )
        self.assertIsNotNone(dispute)
        with self.assertRaises(PaymentError):
            open_dispute(
                self.order.id,
                buyer_id=self.buyer.id,
                reason="Duplicate issue",
            )

    def test_other_buyer_cannot_open_dispute(self):
        other_buyer = User.objects.create_user(
            email="other-dispute@example.com",
            full_name="Other Buyer",
            password="StrongPass123!",
        )
        self.order.status = Order.STATUS_SHIPPED
        self.order.save(update_fields=["status"])
        self.client.force_authenticate(other_buyer)

        response = self.client.post(
            f"/api/v1/orders/{self.order.id}/dispute/",
            {"reason": "Not my order"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(Dispute.objects.filter(order=self.order).exists())

    def test_admin_can_resolve_dispute_by_release_to_seller(self):
        self.order.status = Order.STATUS_SHIPPED
        self.order.save(update_fields=["status"])
        dispute = open_dispute(
            self.order.id,
            buyer_id=self.buyer.id,
            reason="Shipment issue",
        )

        with patch("apps.payments.services.release_to_seller"):
            resolved = resolve_dispute(
                dispute.id,
                resolution=Dispute.RESOLUTION_RELEASE,
                admin_note="Resolved in seller's favour",
                resolved_by=self.seller_user,
            )

        self.order.refresh_from_db()
        self.assertEqual(resolved.status, Dispute.STATUS_RESOLVED)
        self.assertEqual(resolved.resolution, Dispute.RESOLUTION_RELEASE)
        self.assertEqual(self.order.status, Order.STATUS_COMPLETED)

    def test_admin_can_resolve_dispute_by_refund(self):
        self.order.status = Order.STATUS_SHIPPED
        self.order.save(update_fields=["status"])
        payment = self.create_payment(status=Payment.STATUS_SUCCESS)
        dispute = open_dispute(
            self.order.id,
            buyer_id=self.buyer.id,
            reason="Goods not received",
        )

        with patch(
            "apps.payments.services._paystack_request",
            return_value={"status": "pending"},
        ):
            resolved = resolve_dispute(
                dispute.id,
                resolution=Dispute.RESOLUTION_REFUND,
                admin_note="Resolved with refund",
                resolved_by=self.seller_user,
            )

        self.order.refresh_from_db()
        self.assertEqual(resolved.status, Dispute.STATUS_RESOLVED)
        self.assertEqual(resolved.resolution, Dispute.RESOLUTION_REFUND)
        self.assertEqual(self.order.status, Order.STATUS_REFUNDED)
        self.assertTrue(
            EscrowEntry.objects.filter(
                order=self.order,
                type=EscrowEntry.TYPE_REFUND,
                amount=payment.amount,
            ).exists()
        )
