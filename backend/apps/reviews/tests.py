from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.orders.models import Order
from apps.reviews.models import Review
from apps.sellers.models import SellerProfile


class ReviewTests(APITestCase):
    def setUp(self):
        self.buyer = User.objects.create_user(
            email="review-buyer@example.com",
            full_name="Review Buyer",
            password="StrongPass123!",
        )
        seller_user = User.objects.create_user(
            email="review-seller@example.com",
            full_name="Review Seller",
            password="StrongPass123!",
        )
        self.seller = SellerProfile.objects.create(
            user=seller_user,
            farm_name="Review Farm",
            state="Lagos",
            lga="Ikeja",
            address="1 Farm Road",
            phone="+2348012345678",
            status=SellerProfile.STATUS_VERIFIED,
        )
        self.order = Order.objects.create(
            reference="PL-REVIEW-1",
            buyer=self.buyer,
            seller=self.seller,
            subtotal=Decimal("1000.00"),
            platform_fee=Decimal("50.00"),
            total=Decimal("1000.00"),
            delivery_method=Order.DELIVERY_PICKUP,
            delivery_address="Pickup",
            delivery_state="Lagos",
            delivery_lga="Ikeja",
            buyer_phone="+2348022222222",
            status=Order.STATUS_COMPLETED,
        )

    def test_buyer_can_review_completed_order_and_rating_updates(self):
        self.client.force_authenticate(self.buyer)

        response = self.client.post(
            f"/api/v1/orders/{self.order.id}/review/",
            {"rating": 5, "comment": "Excellent birds"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.seller.refresh_from_db()
        self.assertEqual(self.seller.rating_count, 1)
        self.assertEqual(self.seller.rating_avg, Decimal("5.00"))

    def test_completed_order_can_only_be_reviewed_once(self):
        self.client.force_authenticate(self.buyer)
        first = self.client.post(
            f"/api/v1/orders/{self.order.id}/review/",
            {"rating": 4, "comment": "Good"},
            format="json",
        )
        second = self.client.post(
            f"/api/v1/orders/{self.order.id}/review/",
            {"rating": 2, "comment": "Changed mind"},
            format="json",
        )

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Review.objects.filter(order=self.order).count(), 1)

    def test_non_completed_order_cannot_be_reviewed(self):
        self.order.status = Order.STATUS_SHIPPED
        self.order.save(update_fields=["status"])
        self.client.force_authenticate(self.buyer)

        response = self.client.post(
            f"/api/v1/orders/{self.order.id}/review/",
            {"rating": 5},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Review.objects.filter(order=self.order).exists())

    def test_seller_review_list_is_public(self):
        Review.objects.create(
            order=self.order,
            buyer=self.buyer,
            seller=self.seller,
            rating=4,
            comment="Good",
        )

        response = self.client.get(
            f"/api/v1/sellers/{self.seller.id}/reviews/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
