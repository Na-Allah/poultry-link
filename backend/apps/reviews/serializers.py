from rest_framework import serializers

from apps.reviews.models import Review


class ReviewInputSerializer(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(max_length=1000, required=False, allow_blank=True)


class ReviewSerializer(serializers.ModelSerializer):
    buyer_name = serializers.CharField(source="buyer.full_name", read_only=True)

    class Meta:
        model = Review
        fields = (
            "id",
            "rating",
            "comment",
            "buyer_name",
            "created_at",
        )
        read_only_fields = fields