from typing import ClassVar

from django.contrib import admin

from apps.reviews.models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("order", "buyer", "seller", "rating", "created_at")
    list_filter = ("rating",)
    search_fields = ("order__reference", "seller__farm_name", "comment")
    readonly_fields: ClassVar = tuple(field.name for field in Review._meta.fields)
