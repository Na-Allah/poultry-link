import json
from typing import ClassVar

from django.core.exceptions import ObjectDoesNotExist
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.payments.models import Dispute, Payment, Payout
from apps.payments.serializers import (
    PaymentInitializationSerializer,
    DisputeInputSerializer,
    DisputeSerializer,
    PayoutSerializer,
    SellerBankDetailsInputSerializer,
)
from apps.payments.services import (
    PaymentError,
    PaystackError,
    confirm_payment,
    initialize_payment,
    list_banks,
    open_dispute,
    process_paystack_webhook,
    resolve_dispute,
    set_seller_bank_details,
    verify_webhook_signature,
)


class OrderPayView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]
    throttle_classes: ClassVar = [ScopedRateThrottle]
    throttle_scope = "payment_init"

    def post(self, request, order_id):
        serializer = PaymentInitializationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = initialize_payment(
                order_id,
                buyer_id=request.user.id,
                customer_email=serializer.validated_data.get("email", ""),
            )
        except ObjectDoesNotExist:
            return Response(
                {"detail": "Order not found", "code": "order_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        except PaystackError as exc:
            return Response(
                {"detail": str(exc), "code": "payment_provider_error"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except PaymentError as exc:
            return Response(
                {"detail": str(exc), "code": "payment_init_failed"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(result)


class PaymentVerifyView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def get(self, request):
        reference = request.query_params.get("reference", "").strip()
        payment = (
            Payment.objects.select_related("order")
            .filter(provider_reference=reference, order__buyer=request.user)
            .first()
        )
        if payment is None:
            return Response(
                {"detail": "Payment not found", "code": "payment_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        try:
            payment = confirm_payment(reference)
        except PaystackError as exc:
            return Response(
                {"detail": str(exc), "code": "payment_provider_error"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except PaymentError as exc:
            return Response(
                {"detail": str(exc), "code": "payment_not_confirmed"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "status": payment.status,
                "order_id": str(payment.order_id),
            }
        )


class PaystackWebhookView(APIView):
    permission_classes: ClassVar = [AllowAny]
    authentication_classes: ClassVar = []
    throttle_classes: ClassVar = []

    def post(self, request):
        raw_body = request.body
        signature = request.headers.get("x-paystack-signature", "")
        if not verify_webhook_signature(raw_body, signature):
            return Response(
                {"detail": "Invalid webhook signature", "code": "invalid_signature"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        try:
            payload = json.loads(raw_body)
        except ValueError:
            return Response(
                {"detail": "Invalid webhook payload", "code": "invalid_payload"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
            return Response(
                {"detail": "Invalid webhook payload", "code": "invalid_payload"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        event_type = payload.get("event")
        data = payload["data"]
        event_key = data.get("id") or data.get("reference")
        if not isinstance(event_type, str) or not event_key:
            return Response(
                {"detail": "Webhook event is incomplete", "code": "invalid_event"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        event_id = f"{event_type}:{event_key}"
        try:
            processed = process_paystack_webhook(event_id, event_type, payload)
        except PaystackError as exc:
            return Response(
                {"detail": str(exc), "code": "payment_provider_error"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except PaymentError as exc:
            return Response(
                {"detail": str(exc), "code": "webhook_processing_failed"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"received": True, "duplicate": not processed})


class PaystackBanksView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def get(self, request):
        try:
            banks = list_banks()
        except PaystackError as exc:
            return Response(
                {"detail": str(exc), "code": "bank_list_unavailable"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(banks)


class SellerBankDetailsView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def post(self, request):
        profile = getattr(request.user, "seller_profile", None)
        if profile is None:
            return Response(
                {
                    "detail": "Seller profile not found",
                    "code": "seller_profile_not_found",
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = SellerBankDetailsInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            profile = set_seller_bank_details(
                profile.id,
                **serializer.validated_data,
            )
        except PaystackError as exc:
            return Response(
                {"detail": str(exc), "code": "bank_setup_failed"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except PaymentError as exc:
            return Response(
                {"detail": str(exc), "code": "bank_details_invalid"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        masked_number = (
            f"****{profile.account_number[-4:]}" if profile.account_number else ""
        )
        return Response(
            {
                "bank_name": profile.bank_name,
                "account_name": profile.account_name,
                "account_number": masked_number,
            }
        )


class SellerPayoutListView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def get(self, request):
        profile = getattr(request.user, "seller_profile", None)
        if profile is None:
            return Response(
                {
                    "detail": "Seller profile not found",
                    "code": "seller_profile_not_found",
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        payouts = Payout.objects.filter(seller=profile).select_related("order")
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(payouts, request)
        return paginator.get_paginated_response(PayoutSerializer(page, many=True).data)


class OrderDisputeView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def get(self, request, order_id):
        dispute = (
            Dispute.objects.select_related("order")
            .filter(order_id=order_id)
            .filter(order__buyer=request.user)
            .first()
        )
        if dispute is None:
            return Response(
                {"detail": "Dispute not found", "code": "dispute_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(DisputeSerializer(dispute).data)

    def post(self, request, order_id):
        serializer = DisputeInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            dispute = open_dispute(
                order_id,
                buyer_id=request.user.id,
                reason=serializer.validated_data["reason"],
            )
        except PaymentError as exc:
            order_not_found = str(exc) == "Order not found."
            return Response(
                {"detail": str(exc), "code": "dispute_invalid"},
                status=status.HTTP_404_NOT_FOUND
                if order_not_found
                else status.HTTP_400_BAD_REQUEST,
            )
        return Response(DisputeSerializer(dispute).data, status=status.HTTP_201_CREATED)
