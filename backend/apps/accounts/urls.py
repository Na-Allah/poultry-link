from django.urls import path

from apps.accounts.views import (
    ForgotPasswordView,
    LoginView,
    LogoutView,
    MeView,
    RefreshView,
    RegisterView,
    ResendOTPView,
    ResetPasswordView,
    VerifyOTPView,
)


urlpatterns = [
    path("auth/register/", RegisterView.as_view()),
    path("auth/verify/", VerifyOTPView.as_view()),
    path("auth/resend-otp/", ResendOTPView.as_view()),
    path("auth/login/", LoginView.as_view()),
    path("auth/refresh/", RefreshView.as_view()),
    path("auth/logout/", LogoutView.as_view()),
    path("auth/password/forgot/", ForgotPasswordView.as_view()),
    path("auth/password/reset/", ResetPasswordView.as_view()),
    path("me/", MeView.as_view()),
]
