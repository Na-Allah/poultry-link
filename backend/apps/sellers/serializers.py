from rest_framework import serializers

from apps.sellers.models import SellerProfile


class SellerProfileWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = SellerProfile
        fields = [
            "farm_name",
            "description",
            "state",
            "lga",
            "address",
            "phone",
        ]


class SellerProfilePrivateSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    phone_verified = serializers.BooleanField(
        source="user.is_phone_verified",
        read_only=True,
    )
    account_number = serializers.SerializerMethodField()

    def get_account_number(self, profile):
        if not profile.account_number:
            return ""
        return f"****{profile.account_number[-4:]}"

    class Meta:
        model = SellerProfile
        fields = [
            "id",
            "farm_name",
            "description",
            "state",
            "lga",
            "address",
            "phone",
            "status",
            "rating_avg",
            "rating_count",
            "email",
            "phone_verified",
            "bank_name",
            "account_number",
            "account_name",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "rating_avg",
            "rating_count",
            "created_at",
            "bank_name",
            "account_number",
            "account_name",
        ]


class SellerProfilePublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = SellerProfile
        fields = [
            "id",
            "farm_name",
            "description",
            "state",
            "lga",
            "status",
            "rating_avg",
            "rating_count",
            "created_at",
        ]
        read_only_fields = fields
