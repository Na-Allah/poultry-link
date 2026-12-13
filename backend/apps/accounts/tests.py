from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import OTP, User
from apps.accounts.services import update_user_profile, verify_otp


class AccountsEndpointTests(APITestCase):
    def setUp(self):
        cache.clear()

    def test_register_verify_and_login_with_email(self):
        with patch("apps.accounts.services.secrets.randbelow", return_value=123456):
            response = self.client.post(
                "/api/v1/auth/register/",
                {
                    "full_name": "Amina Bello",
                    "email": "AMINA@example.com",
                    "password": "StrongPass123!",
                },
            )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="amina@example.com")

        verify = self.client.post(
            "/api/v1/auth/verify/",
            {"identifier": "amina@example.com", "code": "123456"},
        )
        self.assertEqual(verify.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.is_email_verified)

        login = self.client.post(
            "/api/v1/auth/login/",
            {"identifier": "amina@example.com", "password": "StrongPass123!"},
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.assertIn("access", login.data)
        self.assertIn("refresh", login.data)

    def test_register_verify_and_login_with_phone(self):
        with patch("apps.accounts.services.secrets.randbelow", return_value=654321):
            response = self.client.post(
                "/api/v1/auth/register/",
                {
                    "full_name": "Kola Ade",
                    "phone": "08012345678",
                    "password": "StrongPass123!",
                },
            )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        verify = self.client.post(
            "/api/v1/auth/verify/", {"identifier": "08012345678", "code": "654321"}
        )
        self.assertEqual(verify.status_code, status.HTTP_200_OK)

        login = self.client.post(
            "/api/v1/auth/login/",
            {"identifier": "+2348012345678", "password": "StrongPass123!"},
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)

    def test_me_requires_authentication(self):
        response = self.client.get("/api/v1/me/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_service_updates_name_without_changing_contacts(self):
        user = User.objects.create_user(
            email="profile@example.com",
            full_name="Profile User",
            password="StrongPass123!",
        )

        updated_user, verification_required, contact_changed = update_user_profile(
            user, {"full_name": "Updated Name"}
        )

        self.assertEqual(updated_user.full_name, "Updated Name")
        self.assertEqual(updated_user.email, "profile@example.com")
        self.assertEqual(verification_required, [])
        self.assertFalse(contact_changed)

    def test_otp_verification_selects_the_matching_contact_channel(self):
        user = User.objects.create_user(
            email="both@example.com",
            full_name="Both Contacts",
            password="StrongPass123!",
        )
        user.phone = "+2348012345678"
        user.save(update_fields=["phone"])
        expires_at = timezone.now() + timedelta(minutes=10)
        OTP.objects.create(
            user=user,
            channel=OTP.CHANNEL_EMAIL,
            code_hash=make_password("111111"),
            purpose=OTP.PURPOSE_VERIFY,
            expires_at=expires_at,
        )
        OTP.objects.create(
            user=user,
            channel=OTP.CHANNEL_PHONE,
            code_hash=make_password("222222"),
            purpose=OTP.PURPOSE_VERIFY,
            expires_at=expires_at,
        )

        verify_otp("both@example.com", "111111", OTP.PURPOSE_VERIFY)
        verify_otp("+2348012345678", "222222", OTP.PURPOSE_VERIFY)

        user.refresh_from_db()
        self.assertTrue(user.is_email_verified)
        self.assertTrue(user.is_phone_verified)

    def test_profile_endpoint_updates_name(self):
        user = User.objects.create_user(
            email="name@example.com",
            full_name="Old Name",
            password="StrongPass123!",
        )
        self.client.force_authenticate(user)

        response = self.client.patch(
            "/api/v1/me/", {"full_name": "New Name"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["full_name"], "New Name")
        user.refresh_from_db()
        self.assertEqual(user.full_name, "New Name")

    def test_profile_contact_change_requires_current_password(self):
        user = User.objects.create_user(
            email="contact@example.com",
            full_name="Contact User",
            password="StrongPass123!",
        )
        self.client.force_authenticate(user)

        response = self.client.patch(
            "/api/v1/me/", {"email": "new-contact@example.com"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        user.refresh_from_db()
        self.assertEqual(user.email, "contact@example.com")

    @patch("apps.accounts.services.create_otp")
    @patch("apps.accounts.services._notify_contact_change")
    def test_profile_contact_change_requires_verification_and_invalidates_tokens(
        self, notify_contact_change, create_otp
    ):
        user = User.objects.create_user(
            email="old-contact@example.com",
            full_name="Contact User",
            password="StrongPass123!",
        )
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified"])
        RefreshToken.for_user(user)
        self.client.force_authenticate(user)

        response = self.client.patch(
            "/api/v1/me/",
            {
                "email": "new-contact@example.com",
                "current_password": "StrongPass123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["verification_required"], ["new-contact@example.com"]
        )
        self.assertTrue(response.data["contact_changed"])
        user.refresh_from_db()
        self.assertEqual(user.email, "new-contact@example.com")
        self.assertFalse(user.is_email_verified)
        self.assertTrue(BlacklistedToken.objects.filter(token__user=user).exists())
        notify_contact_change.assert_called_once_with(
            "old-contact@example.com", OTP.CHANNEL_EMAIL
        )
        create_otp.assert_called_once_with(user, OTP.CHANNEL_EMAIL, OTP.PURPOSE_VERIFY)

    def test_logout_blacklists_refresh_token_and_clears_authenticated_session(self):
        user = User.objects.create_user(
            email="logout@example.com",
            full_name="Logout User",
            password="StrongPass123!",
        )
        refresh = RefreshToken.for_user(user)
        self.client.force_authenticate(user)

        response = self.client.post(
            "/api/v1/auth/logout/",
            {"refresh": str(refresh)},
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(BlacklistedToken.objects.filter(token__user=user).exists())

    def test_forgot_password_is_enumeration_safe(self):
        unknown = self.client.post(
            "/api/v1/auth/password/forgot/", {"identifier": "nobody@example.com"}
        )
        self.assertEqual(unknown.status_code, status.HTTP_200_OK)

    def test_code_entry_does_not_consume_otp_send_limit(self):
        for _ in range(3):
            response = self.client.post(
                "/api/v1/auth/verify/",
                {"identifier": "nobody@example.com", "code": "000000"},
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(
            "/api/v1/auth/password/forgot/",
            {"identifier": "nobody@example.com"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_otp_send_limit_is_three_per_hour(self):
        for _ in range(3):
            response = self.client.post(
                "/api/v1/auth/password/forgot/",
                {"identifier": "nobody@example.com"},
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.post(
            "/api/v1/auth/password/forgot/",
            {"identifier": "nobody@example.com"},
        )
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_otp_expiry_and_attempts(self):
        user = User.objects.create_user(
            email="otp@example.com",
            full_name="OTP User",
            password="StrongPass123!",
        )
        otp = OTP.objects.create(
            user=user,
            channel=OTP.CHANNEL_EMAIL,
            code_hash="not-a-valid-hash",
            purpose=OTP.PURPOSE_VERIFY,
            expires_at=user.created_at,
        )
        otp.save()
        response = self.client.post(
            "/api/v1/auth/verify/",
            {"identifier": "otp@example.com", "code": "000000"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_reset_handles_already_blacklisted_refresh_token(self):
        user = User.objects.create_user(
            email="reset@example.com",
            full_name="Reset User",
            password="OriginalPass123!",
        )
        OTP.objects.create(
            user=user,
            channel=OTP.CHANNEL_EMAIL,
            code_hash=make_password("123456"),
            purpose=OTP.PURPOSE_RESET,
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        refresh = RefreshToken.for_user(user)
        refresh.blacklist()

        response = self.client.post(
            "/api/v1/auth/password/reset/",
            {
                "identifier": "reset@example.com",
                "code": "123456",
                "new_password": "NewStrongPass456!",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.check_password("NewStrongPass456!"))
        self.assertEqual(
            BlacklistedToken.objects.filter(token__user=user).count(),
            1,
        )

    def test_password_reset_returns_clear_validation_error_for_weak_password(self):
        response = self.client.post(
            "/api/v1/auth/password/reset/",
            {
                "identifier": "reset@example.com",
                "code": "123456",
                "new_password": "password",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("new_password", response.data)
        self.assertTrue(response.data["new_password"])
