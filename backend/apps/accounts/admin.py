from django.contrib import admin

from apps.accounts.models import OTP, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "email",
        "phone",
        "full_name",
        "is_email_verified",
        "is_phone_verified",
        "is_active",
    )
    search_fields = ("email", "phone", "full_name")


@admin.register(OTP)
class OTPAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "channel",
        "purpose",
        "attempts",
        "expires_at",
        "used_at",
    )
