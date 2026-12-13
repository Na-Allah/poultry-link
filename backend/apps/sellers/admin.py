from django.contrib import admin
from django.utils.html import format_html

from apps.sellers.models import SellerProfile


@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):
    list_display = ["farm_name", "user", "state", "status", "created_at"]
    list_filter = ["status", "state"]
    search_fields = ["farm_name", "phone", "user__email", "user__phone"]
    actions = ["verify_sellers", "suspend_sellers"]

    @admin.action(description="Verify selected sellers")
    def verify_sellers(self, request, queryset):
        queryset.update(status=SellerProfile.STATUS_VERIFIED)

    @admin.action(description="Suspend selected sellers")
    def suspend_sellers(self, request, queryset):
        queryset.update(status=SellerProfile.STATUS_SUSPENDED)
