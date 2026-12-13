from django.urls import path

from apps.payments.views import (
    OrderDisputeView,
    OrderPayView,
    PaymentVerifyView,
    PaystackBanksView,
    PaystackWebhookView,
    SellerBankDetailsView,
    SellerPayoutListView,
)

urlpatterns = [
    path("orders/<uuid:order_id>/pay/", OrderPayView.as_view()),
    path("orders/<uuid:order_id>/dispute/", OrderDisputeView.as_view()),
    path("payments/verify/", PaymentVerifyView.as_view()),
    path("payments/webhook/", PaystackWebhookView.as_view()),
    path("payments/banks/", PaystackBanksView.as_view()),
    path("sellers/me/bank-details/", SellerBankDetailsView.as_view()),
    path("sellers/me/payouts/", SellerPayoutListView.as_view()),
]
