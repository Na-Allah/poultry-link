from django.urls import path

from apps.orders.views import (
    OrderCancelView,
    OrderConfirmReceivedView,
    OrderDetailView,
    OrderListCreateView,
    OrderShipView,
)

urlpatterns = [
    path("orders/", OrderListCreateView.as_view()),
    path("orders/<uuid:order_id>/", OrderDetailView.as_view()),
    path("orders/<uuid:order_id>/cancel/", OrderCancelView.as_view()),
    path("orders/<uuid:order_id>/ship/", OrderShipView.as_view()),
    path(
        "orders/<uuid:order_id>/confirm-received/",
        OrderConfirmReceivedView.as_view(),
    ),
]
