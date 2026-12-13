from typing import ClassVar

from django.conf import settings
from django.contrib import admin, messages

from apps.orders.models import Order
from apps.orders.services import OrderValidationError, mark_paid


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display: ClassVar = ["reference", "buyer", "seller", "status", "total", "created_at"]
    list_filter: ClassVar = ["status", "created_at"]
    search_fields: ClassVar = ["reference", "buyer__email", "buyer__phone"]
    readonly_fields: ClassVar = [
        "reference",
        "subtotal",
        "platform_fee",
        "total",
        "paid_at",
        "shipped_at",
        "delivered_confirmed_at",
        "auto_confirm_at",
        "expires_at",
    ]
    actions: ClassVar = ["mark_paid_for_development"]

    @admin.action(description="Mark selected order paid (development only)")
    def mark_paid_for_development(self, request, queryset):
        if not settings.DEBUG:
            self.message_user(
                request,
                "The mark-paid action is only available in development.",
                level=messages.ERROR,
            )
            return

        changed = 0
        for order in queryset:
            try:
                mark_paid(order.id)
                changed += 1
            except OrderValidationError:
                continue
        self.message_user(
            request,
            f"{changed} order(s) marked paid.",
            level=messages.SUCCESS,
        )
