from django.urls import path

from apps.catalog.views import (
    CategoryListView,
    ListingDetailView,
    ListingImageView,
    ListingListView,
    SellerListingListCreateView,
)


urlpatterns = [
    path("categories/", CategoryListView.as_view()),
    path("listings/", ListingListView.as_view()),
    path("listings/<uuid:listing_id>/", ListingDetailView.as_view()),
    path("listings/<uuid:listing_id>/images/", ListingImageView.as_view()),
    path("sellers/me/listings/", SellerListingListCreateView.as_view()),
]
