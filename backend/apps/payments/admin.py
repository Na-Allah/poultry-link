from typing import ClassVar

from django.contrib import admin, messages

from apps.payments.models import Dispute, EscrowEntry, Payment, Payout, WebhookEvent
from apps.payments.services import PaymentError, resolve_dispute, retry_payout


class ReadOnlyLedgerAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Payment)
class PaymentAdmin(ReadOnlyLedgerAdmin):
    list_display = ("provider_reference", "order", "amount", "status", "paid_at")
    list_filter = ("status", "provider")
    search_fields = ("provider_reference", "order__reference")
    readonly_fields: ClassVar = tuple(field.name for field in Payment._meta.fields)
    actions = ("refund_selected_orders",)

    @admin.action(description="Request Paystack refund for selected payments")
    def refund_selected_orders(self, request, queryset):
        refunded = 0
        for payment in queryset.select_related("order"):
            try:
                refund_buyer(payment.order_id)
            except PaymentError as exc:
                self.message_user(request, str(exc), level=messages.ERROR)
            else:
                refunded += 1
        if refunded:
            self.message_user(
                request,
                f"Requested refunds for {refunded} order(s).",
                level=messages.SUCCESS,
            )


@admin.register(EscrowEntry)
class EscrowEntryAdmin(ReadOnlyLedgerAdmin):
    list_display = ("order", "type", "amount", "created_at")
    list_filter = ("type",)
    search_fields = ("order__reference",)
    readonly_fields: ClassVar = tuple(field.name for field in EscrowEntry._meta.fields)


@admin.register(Payout)
class PayoutAdmin(ReadOnlyLedgerAdmin):
    list_display = ("order", "seller", "amount", "status", "provider_reference")
    list_filter = ("status",)
    search_fields = ("order__reference", "provider_reference", "seller__farm_name")
    readonly_fields: ClassVar = tuple(field.name for field in Payout._meta.fields)
    actions = ("retry_selected_payouts",)

    @admin.action(description="Retry selected failed payouts")
    def retry_selected_payouts(self, request, queryset):
        retried = 0
        for payout in queryset.filter(status=Payout.STATUS_FAILED):
            retry_payout(payout.id)
            retried += 1
        if retried:
            self.message_user(
                request,
                f"Retried {retried} payout(s).",
                level=messages.SUCCESS,
            )


@admin.register(WebhookEvent)
class WebhookEventAdmin(ReadOnlyLedgerAdmin):
    list_display = ("event_id", "type", "processed_at", "created_at")
    list_filter = ("type",)
    search_fields = ("event_id",)
    readonly_fields: ClassVar = tuple(field.name for field in WebhookEvent._meta.fields)


@admin.register(Dispute)
class DisputeAdmin(admin.ModelAdmin):
    list_display = ("order", "opened_by", "status", "resolution", "resolved_at")
    list_filter = ("status", "resolution")
    search_fields = ("order__reference", "reason")
    readonly_fields: ClassVar = (
        "id",
        "order",
        "opened_by",
        "status",
        "resolution",
        "reason",
        "resolved_by",
        "resolved_at",
        "created_at",
        "updated_at",
    )
    actions = ("release_to_seller", "refund_buyer")

    @admin.action(description="Resolve disputes by releasing payment to the seller")
    def release_to_seller(self, request, queryset):
        resolved = 0
        for dispute in queryset.filter(status=Dispute.STATUS_OPEN):
            try:
                resolve_dispute(
                    dispute.id,
                    resolution=Dispute.RESOLUTION_RELEASE,
                    admin_note=request.POST.get("admin_note", ""),
                    resolved_by=request.user,
                )
            except PaymentError as exc:
                self.message_user(request, str(exc), level=messages.ERROR)
            else:
                resolved += 1
        if resolved:
            self.message_user(
                request,
                f"Resolved {resolved} dispute(s) with release to seller.",
                level=messages.SUCCESS,
            )

    @admin.action(description="Resolve disputes by refunding the buyer")
    def refund_buyer(self, request, queryset):
        resolved = 0
        for dispute in queryset.filter(status=Dispute.STATUS_OPEN):
            try:
                resolve_dispute(
                    dispute.id,
                    resolution=Dispute.RESOLUTION_REFUND,
                    admin_note=request.POST.get("admin_note", ""),
                    resolved_by=request.user,
                )
            except PaymentError as exc:
                self.message_user(request, str(exc), level=messages.ERROR)
            else:
                resolved += 1
        if resolved:
            self.message_user(
                request,
                f"Resolved {resolved} dispute(s) with buyer refund.",
                level=messages.SUCCESS,
            )
