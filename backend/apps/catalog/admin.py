from django.contrib import admin
from apps.catalog.models import Category, Listing, ListingImage


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "parent"]
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ["name", "slug"]


class ListingImageInline(admin.TabularInline):
    model = ListingImage
    extra = 0


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ["title", "seller", "category", "price", "status", "created_at"]
    list_filter = ["status", "category", "state"]
    search_fields = ["title", "description", "seller__farm_name"]
    inlines = [ListingImageInline]
