from rest_framework import serializers

from apps.catalog.models import Category, Listing, ListingImage


class CategorySerializer(serializers.ModelSerializer):
    parent = serializers.UUIDField(source="parent_id", read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "parent"]
        read_only_fields = ["id", "name", "slug", "parent"]


class ListingImageSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = ListingImage
        fields = ["id", "url", "position", "created_at"]
        read_only_fields = ["id", "url", "position", "created_at"]

    def get_url(self, obj):
        request = self.context.get("request")
        return request.build_absolute_uri(obj.url) if request else obj.url


class ListingCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Listing
        fields = [
            "category",
            "title",
            "description",
            "price",
            "unit",
            "quantity_available",
            "min_order_qty",
            "breed",
            "age_weeks",
            "state",
            "lga",
            "status",
        ]

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        return value

    def validate_quantity_available(self, value):
        if value < 0:
            raise serializers.ValidationError("Quantity cannot be negative.")
        return value


class ListingPublicSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    images = ListingImageSerializer(many=True, read_only=True)
    seller = serializers.SerializerMethodField()

    class Meta:
        model = Listing
        fields = [
            "id",
            "seller",
            "category",
            "title",
            "description",
            "price",
            "unit",
            "quantity_available",
            "min_order_qty",
            "breed",
            "age_weeks",
            "state",
            "lga",
            "status",
            "images",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_seller(self, obj):
        return {
            "id": str(obj.seller_id),
            "farm_name": obj.seller.farm_name,
            "state": obj.seller.state,
            "lga": obj.seller.lga,
            "status": obj.seller.status,
            "rating_avg": str(obj.seller.rating_avg),
            "rating_count": obj.seller.rating_count,
        }
