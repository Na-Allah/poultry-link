from typing import ClassVar

from rest_framework import serializers

from apps.orders.models import Order, OrderItem


class OrderItemInputSerializer(serializers.Serializer):
    listing = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)


class OrderItemSerializer(serializers.ModelSerializer):
    listing = serializers.UUIDField(source="listing_id", read_only=True)

    class Meta:
        model = OrderItem
        fields: ClassVar = [
            "id",
            "listing",
            "title_snapshot",
            "unit_price",
            "quantity",
            "line_total",
        ]
        read_only_fields = fields


class OrderCreateSerializer(serializers.Serializer):
    items = OrderItemInputSerializer(many=True)
    delivery_method = serializers.ChoiceField(
        choices=Order.DELIVERY_METHOD_CHOICES,
    )
    delivery_address = serializers.CharField(max_length=255)
    delivery_state = serializers.CharField(max_length=100)
    delivery_lga = serializers.CharField(max_length=100)
    buyer_phone = serializers.CharField(max_length=20)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("At least one item is required.")
        listing_ids = [item["listing"] for item in value]
        if len(set(listing_ids)) != len(listing_ids):
            raise serializers.ValidationError(
                "Duplicate listings must be combined into one quantity."
            )
        return value


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    seller = serializers.UUIDField(source="seller_id", read_only=True)
    buyer = serializers.UUIDField(source="buyer_id", read_only=True)

    class Meta:
        model = Order
        fields: ClassVar = [
            "id",
            "reference",
            "buyer",
            "seller",
            "status",
            "subtotal",
            "platform_fee",
            "total",
            "delivery_method",
            "delivery_address",
            "delivery_state",
            "delivery_lga",
            "buyer_phone",
            "paid_at",
            "shipped_at",
            "delivered_confirmed_at",
            "auto_confirm_at",
            "expires_at",
            "items",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
