from django.urls import path

from apps.reviews.views import OrderReviewView, SellerReviewListView

urlpatterns = [
    path("orders/<uuid:order_id>/review/", OrderReviewView.as_view()),
    path("sellers/<uuid:seller_id>/reviews/", SellerReviewListView.as_view()),
]