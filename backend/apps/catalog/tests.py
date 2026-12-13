from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.catalog.models import Category, Listing
from apps.sellers.models import SellerProfile


class CatalogEndpointTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.category = Category.objects.create(name="Broilers", slug="broilers")
        self.user = User.objects.create_user(
            email="seller@example.com",
            full_name="Seller",
            password="StrongPass123!",
        )
        self.profile = SellerProfile.objects.create(
            user=self.user,
            farm_name="Green Acres",
            state="Lagos",
            lga="Ikeja",
            address="12 Farm Road",
            phone="+2348012345678",
            status=SellerProfile.STATUS_VERIFIED,
        )

    def authenticate(self, user=None):
        self.client.force_authenticate(user or self.user)

    def listing_payload(self):
        return {
            "category": str(self.category.id),
            "title": "Healthy Broiler Birds",
            "description": "Vaccinated broilers ready for delivery",
            "price": "4500.00",
            "unit": "bird",
            "quantity_available": 20,
            "min_order_qty": 1,
            "breed": "Cobb 500",
            "age_weeks": 8,
            "state": "Lagos",
            "lga": "Ikeja",
            "status": "active",
        }

    def test_unverified_seller_cannot_create_listing(self):
        self.profile.status = SellerProfile.STATUS_PENDING
        self.profile.save(update_fields=["status"])
        self.authenticate()
        response = self.client.post("/api/v1/listings/", self.listing_payload())
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_verified_seller_creates_and_buyer_searches_listing(self):
        self.authenticate()
        created = self.client.post("/api/v1/listings/", self.listing_payload())
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(user=None)
        searched = self.client.get(
            "/api/v1/listings/",
            {"q": "broiler", "category": str(self.category.id), "state": "Lagos"},
        )
        self.assertEqual(searched.status_code, status.HTTP_200_OK)
        self.assertEqual(searched.data["count"], 1)
        self.assertEqual(searched.data["results"][0]["title"], "Healthy Broiler Birds")

    def test_seller_cannot_edit_another_sellers_listing(self):
        listing = Listing.objects.create(
            seller=self.profile,
            category=self.category,
            title="Private Listing",
            description="Description",
            price="3000.00",
            unit="bird",
            quantity_available=5,
            min_order_qty=1,
            state="Lagos",
            lga="Ikeja",
            status=Listing.STATUS_ACTIVE,
        )
        other = User.objects.create_user(
            email="other@example.com",
            full_name="Other Seller",
            password="StrongPass123!",
        )
        other_profile = SellerProfile.objects.create(
            user=other,
            farm_name="Other Farm",
            state="Oyo",
            lga="Ibadan",
            address="2 Farm Road",
            phone="+2348099999999",
            status=SellerProfile.STATUS_VERIFIED,
        )
        self.authenticate(other)
        response = self.client.patch(
            f"/api/v1/listings/{listing.id}/",
            {"title": "Stolen Title"},
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        listing.refresh_from_db()
        self.assertEqual(listing.title, "Private Listing")

    def test_only_active_verified_listings_are_public(self):
        Listing.objects.create(
            seller=self.profile,
            category=self.category,
            title="Draft Listing",
            description="Description",
            price="3000.00",
            unit="bird",
            quantity_available=5,
            state="Lagos",
            lga="Ikeja",
            status=Listing.STATUS_DRAFT,
        )
        response = self.client.get("/api/v1/listings/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)

    def test_public_detail_does_not_show_draft_listing(self):
        listing = Listing.objects.create(
            seller=self.profile,
            category=self.category,
            title="Draft Listing",
            description="Description",
            price="3000.00",
            unit="bird",
            quantity_available=5,
            state="Lagos",
            lga="Ikeja",
            status=Listing.STATUS_DRAFT,
        )
        response = self.client.get(f"/api/v1/listings/{listing.id}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_protected_listing_actions_require_authentication(self):
        response = self.client.post("/api/v1/listings/", self.listing_payload())
        self.assertIn(
            response.status_code,
            [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN],
        )
