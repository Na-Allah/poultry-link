import re

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.accounts.models import User


def normalize_phone(value):
    digits = "".join(char for char in value if char.isdigit())
    if digits.startswith("234"):
        return "+" + digits
    if digits.startswith("0"):
        return "+234" + digits[1:]
    return "+" + digits if digits else value


class RegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get("email", "").strip().lower()
        phone = (
            normalize_phone(attrs.get("phone", "").strip())
            if attrs.get("phone")
            else ""
        )
        if not email and not phone:
            raise serializers.ValidationError("Email or phone is required")
        if phone and not re.fullmatch(r"\+234\d{10}", phone):
            raise serializers.ValidationError(
                {"phone": "Enter a valid Nigerian phone number"}
            )
        validate_password(attrs["password"])
        attrs["email"] = email or None
        attrs["phone"] = phone or None
        return attrs


class IdentifierCodeSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254)
    code = serializers.CharField(max_length=6, min_length=6)

    def validate_identifier(self, value):
        value = value.strip()
        return value.lower() if "@" in value else normalize_phone(value)


class ResendSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254)

    def validate_identifier(self, value):
        value = value.strip()
        return value.lower() if "@" in value else normalize_phone(value)


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254)
    password = serializers.CharField(write_only=True)

    def validate_identifier(self, value):
        value = value.strip()
        return value.lower() if "@" in value else normalize_phone(value)


class ForgotPasswordSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254)

    def validate_identifier(self, value):
        value = value.strip()
        return value.lower() if "@" in value else normalize_phone(value)


class ResetPasswordSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254)
    code = serializers.CharField(max_length=6, min_length=6)
    new_password = serializers.CharField(write_only=True)

    def validate_identifier(self, value):
        value = value.strip()
        return value.lower() if "@" in value else normalize_phone(value)

    def validate_new_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value


class UserSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)
    phone = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    current_password = serializers.CharField(
        write_only=True, required=False, allow_blank=True
    )

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "phone",
            "full_name",
            "is_email_verified",
            "is_phone_verified",
            "created_at",
            "current_password",
        ]
        read_only_fields = [
            "id",
            "is_email_verified",
            "is_phone_verified",
            "created_at",
        ]

    def validate_email(self, value):
        if value is None:
            return None
        return value.strip().lower() or None

    def validate_phone(self, value):
        if value is None or not value.strip():
            return None
        phone = normalize_phone(value.strip())
        if not re.fullmatch(r"\+234\d{10}", phone):
            raise serializers.ValidationError("Enter a valid Nigerian phone number")
        return phone

    def validate(self, attrs):
        email = attrs.get("email", self.instance.email)
        phone = attrs.get("phone", self.instance.phone)
        if not email and not phone:
            raise serializers.ValidationError("Email or phone is required")
        return attrs
