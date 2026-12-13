from rest_framework import serializers

from apps.payments.models import Dispute, Payout


class SellerBankDetailsInputSerializer(serializers.Serializer):
    account_number = serializers.RegexField(r"^\d{10}$")
    bank_code = serializers.CharField(max_length=20)


class PaymentInitializationSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False)


class PayoutSerializer(serializers.ModelSerializer):
    order_reference = serializers.CharField(source="order.reference", read_only=True)

    class Meta:
        model = Payout
        fields = (
            "id",
            "order_reference",
            "amount",
            "status",
            "provider_reference",
            "failure_reason",
            "created_at",
        )
        read_only_fields = fields


class DisputeInputSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=1000)


class DisputeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dispute
        fields = (
            "id",
            "order",
            "reason",
            "status",
            "resolution",
            "admin_note",
            "resolved_at",
            "created_at",
        )
        read_only_fields = fields
