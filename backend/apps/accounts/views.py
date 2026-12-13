from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.models import OTP
from apps.accounts.serializers import (
    ForgotPasswordSerializer,
    IdentifierCodeSerializer,
    LoginSerializer,
    RegisterSerializer,
    ResendSerializer,
    ResetPasswordSerializer,
    UserSerializer,
)
from apps.accounts.services import (
    login_user,
    register_user,
    resend_otp,
    reset_password,
    update_user_profile,
    verify_otp,
)
from apps.accounts.throttles import IdentifierScopedThrottle


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [IdentifierScopedThrottle]
    throttle_scope = "otp_send"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            register_user(**serializer.validated_data)
        except (ValueError, DjangoValidationError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {"detail": "If an account is eligible, an OTP has been sent."},
            status=status.HTTP_201_CREATED,
        )


class VerifyOTPView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [IdentifierScopedThrottle]
    throttle_scope = "otp_verify"

    def post(self, request):
        serializer = IdentifierCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            verify_otp(
                serializer.validated_data["identifier"],
                serializer.validated_data["code"],
                OTP.PURPOSE_VERIFY,
            )
        except ValueError as exc:
            return Response(
                {"detail": str(exc), "code": "invalid_otp"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"detail": "Account verified."})


class ResendOTPView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [IdentifierScopedThrottle]
    throttle_scope = "otp_send"

    def post(self, request):
        serializer = ResendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resend_otp(serializer.validated_data["identifier"])
        return Response({"detail": "If an account is eligible, an OTP has been sent."})


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [IdentifierScopedThrottle]
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            tokens = login_user(**serializer.validated_data)
        except ValueError as exc:
            return Response(
                {"detail": str(exc), "code": "invalid_credentials"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(tokens)


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [IdentifierScopedThrottle]
    throttle_scope = "otp_send"

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resend_otp(serializer.validated_data["identifier"], purpose=OTP.PURPOSE_RESET)
        return Response(
            {"detail": "If an account exists, reset instructions have been sent."}
        )


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [IdentifierScopedThrottle]
    throttle_scope = "otp_verify"

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            reset_password(
                serializer.validated_data["identifier"],
                serializer.validated_data["code"],
                serializer.validated_data["new_password"],
            )
        except (ValueError, DjangoValidationError) as exc:
            return Response(
                {"detail": str(exc), "code": "invalid_reset"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"detail": "Password reset successfully."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            user, verification_required, contact_changed = update_user_profile(
                request.user, serializer.validated_data
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        response_data = UserSerializer(user).data
        response_data["verification_required"] = verification_required
        response_data["contact_changed"] = contact_changed
        return Response(response_data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh = request.data.get("refresh")
        if not refresh:
            return Response(
                {"detail": "Refresh token is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            RefreshToken(refresh).blacklist()
        except Exception:
            return Response(
                {"detail": "Invalid refresh token"}, status=status.HTTP_400_BAD_REQUEST
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]
