from django.urls import path

from apps.sellers.views import (
    SellerProfileCreateView,
    SellerProfileMeView,
    SellerProfilePublicView,
)


urlpatterns = [
    path("sellers/", SellerProfileCreateView.as_view()),
    path("sellers/me/", SellerProfileMeView.as_view()),
    path("sellers/<uuid:seller_id>/", SellerProfilePublicView.as_view()),
]
