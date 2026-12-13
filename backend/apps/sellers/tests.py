from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.sellers.models import SellerProfile


class SellerEndpointTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email="seller@example.com",
            full_name="Seller User",
            password="StrongPass123!",
        )
        self.user.is_email_verified = True
        self.user.save(update_fields=["is_email_verified"])
        self.client.force_authenticate(self.user)

    def test_create_seller_profile_starts_pending(self):
        response = self.client.post(
            "/api/v1/sellers/",
            {
                "farm_name": "Green Acres",
                "description": "Quality poultry",
                "state": "Lagos",
                "lga": "Ikeja",
                "address": "12 Farm Road",
                "phone": "+2348012345678",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], SellerProfile.STATUS_PENDING)

    def test_seller_cannot_create_profile_twice(self):
        SellerProfile.objects.create(
            user=self.user,
            farm_name="Green Acres",
            state="Lagos",
            lga="Ikeja",
            address="12 Farm Road",
            phone="+2348012345678",
        )
        response = self.client.post(
            "/api/v1/sellers/",
            {
                "farm_name": "Another Farm",
                "state": "Oyo",
                "lga": "Ibadan",
                "address": "1 Road",
                "phone": "+2348011111111",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_public_profile_hides_suspended_seller(self):
        profile = SellerProfile.objects.create(
            user=self.user,
            farm_name="Suspended Farm",
            state="Lagos",
            lga="Ikeja",
            address="12 Farm Road",
            phone="+2348012345678",
            status=SellerProfile.STATUS_SUSPENDED,
        )
        response = self.client.get(f"/api/v1/sellers/{profile.id}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_me_requires_profile_and_owner_can_update(self):
        missing = self.client.get("/api/v1/sellers/me/")
        self.assertEqual(missing.status_code, status.HTTP_404_NOT_FOUND)

        profile = SellerProfile.objects.create(
            user=self.user,
            farm_name="Green Acres",
            state="Lagos",
            lga="Ikeja",
            address="12 Farm Road",
            phone="+2348012345678",
        )
        response = self.client.patch(
            "/api/v1/sellers/me/",
            {"farm_name": "Green Acres Poultry"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        profile.refresh_from_db()
        self.assertEqual(profile.farm_name, "Green Acres Poultry")
