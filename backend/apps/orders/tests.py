from datetime import timedelta
from decimal import Decimal

from django.core.cache import cache
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.catalog.models import Category, Listing
from apps.orders.models import Order
from apps.orders.services import (
    OrderValidationError,
    confirm_received,
    create_order,
    expire_unpaid_orders,
    mark_paid,
    ship_order,
)
from apps.payments.models import Payment
from apps.sellers.models import SellerProfile


class OrderTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.buyer = User.objects.create_user(
            email="buyer@example.com",
            full_name="Buyer",
            password="StrongPass123!",
        )
        self.buyer.is_email_verified = True
        self.buyer.save(update_fields=["is_email_verified"])

        self.seller_user = User.objects.create_user(
            email="seller@example.com",
            full_name="Seller",
            password="StrongPass123!",
        )
        self.seller_user.is_email_verified = True
        self.seller_user.save(update_fields=["is_email_verified"])
        self.seller = SellerProfile.objects.create(
            user=self.seller_user,
            farm_name="Green Acres",
            state="Lagos",
            lga="Ikeja",
            address="12 Farm Road",
            phone="+2348012345678",
            status=SellerProfile.STATUS_VERIFIED,
        )
        self.category = Category.objects.create(name="Broilers", slug="broilers")
        self.listing = Listing.objects.create(
            seller=self.seller,
            category=self.category,
            title="Healthy Broilers",
            description="Vaccinated birds",
            price=Decimal("4500.00"),
            unit="bird",
            quantity_available=10,
            min_order_qty=2,
            state="Lagos",
            lga="Ikeja",
            status=Listing.STATUS_ACTIVE,
        )

    def checkout_payload(self, quantity=2, listing=None):
        return {
            "items": [
                {"listing": str((listing or self.listing).id), "quantity": quantity}
            ],
            "delivery_method": "seller_delivery",
            "delivery_address": "25 Buyer Street",
            "delivery_state": "Lagos",
            "delivery_lga": "Ikeja",
            "buyer_phone": "+2348022222222",
        }

    def authenticate_buyer(self):
        self.client.force_authenticate(self.buyer)

    def authenticate_seller(self):
        self.client.force_authenticate(self.seller_user)

    def create_successful_payment(self, order):
        return Payment.objects.create(
            order=order,
            provider_reference=f"TEST-{order.id}",
            amount=order.total,
            status=Payment.STATUS_SUCCESS,
        )

    def create_order_via_api(self, quantity=2):
        self.authenticate_buyer()
        return self.client.post(
            "/api/v1/orders/", self.checkout_payload(quantity), format="json"
        )

    def test_create_order_reserves_stock_and_computes_totals(self):
        response = self.create_order_via_api()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        order = Order.objects.get(id=response.data["id"])
        self.assertEqual(order.status, Order.STATUS_PENDING_PAYMENT)
        self.assertEqual(order.subtotal, Decimal("9000.00"))
        self.assertEqual(order.total, Decimal("9000.00"))
        self.assertEqual(order.platform_fee, Decimal("450.00"))
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.quantity_available, 8)

    def test_create_order_rejects_insufficient_stock(self):
        response = self.create_order_via_api(quantity=11)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.quantity_available, 10)

    def test_create_order_rejects_single_seller_mixed_items(self):
        other_category = Category.objects.create(name="Feeds", slug="feeds")
        other_listing = Listing.objects.create(
            seller=SellerProfile.objects.create(
                user=User.objects.create_user(
                    email="other-seller@example.com",
                    full_name="Other Seller",
                    password="StrongPass123!",
                ),
                farm_name="Other Farm",
                state="Oyo",
                lga="Ibadan",
                address="2 Farm Road",
                phone="+2348099999999",
                status=SellerProfile.STATUS_VERIFIED,
            ),
            category=other_category,
            title="Layer Feed",
            description="Feed",
            price=Decimal("12000.00"),
            unit="bag",
            quantity_available=5,
            state="Oyo",
            lga="Ibadan",
            status=Listing.STATUS_ACTIVE,
        )
        self.authenticate_buyer()
        payload = self.checkout_payload()
        payload["items"].append({"listing": str(other_listing.id), "quantity": 1})

        response = self.client.post("/api/v1/orders/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_buyer_cancel_restores_stock(self):
        created = self.create_order_via_api()
        order_id = created.data["id"]
        self.authenticate_buyer()

        response = self.client.post(f"/api/v1/orders/{order_id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order = Order.objects.get(id=order_id)
        self.assertEqual(order.status, Order.STATUS_CANCELLED)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.quantity_available, 10)

    def test_expire_unpaid_order_restores_stock(self):
        created = self.create_order_via_api()
        order = Order.objects.get(id=created.data["id"])
        order.expires_at = timezone.now() - timedelta(minutes=1)
        order.save(update_fields=["expires_at"])

        count = expire_unpaid_orders()

        self.assertEqual(count, 1)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_CANCELLED)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.quantity_available, 10)

    def test_full_phase_three_state_transition(self):
        created = self.create_order_via_api()
        order = Order.objects.get(id=created.data["id"])

        marked_paid = mark_paid(order.id)
        self.assertEqual(marked_paid.status, Order.STATUS_PAID)
        self.create_successful_payment(order)
        shipped = ship_order(order.id)
        self.assertEqual(shipped.status, Order.STATUS_SHIPPED)
        self.assertIsNotNone(shipped.auto_confirm_at)
        confirmed = confirm_received(order.id)
        self.assertEqual(confirmed.status, Order.STATUS_COMPLETED)

    def test_invalid_transition_is_rejected_by_service(self):
        order = create_order(
            self.buyer,
            items=[{"listing": self.listing.id, "quantity": 2}],
            delivery_method=Order.DELIVERY_PICKUP,
            delivery_address="Pickup",
            delivery_state="Lagos",
            delivery_lga="Ikeja",
            buyer_phone="+2348022222222",
        )

        with self.assertRaises(OrderValidationError):
            ship_order(order.id)

    def test_buyer_cannot_read_another_buyers_order(self):
        created = self.create_order_via_api()
        order_id = created.data["id"]
        other = User.objects.create_user(
            email="other-buyer@example.com",
            full_name="Other Buyer",
            password="StrongPass123!",
        )
        self.client.force_authenticate(other)

        response = self.client.get(f"/api/v1/orders/{order_id}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_seller_can_list_paid_orders(self):
        created = self.create_order_via_api()
        order = Order.objects.get(id=created.data["id"])
        mark_paid(order.id)
        self.authenticate_seller()

        response = self.client.get(
            "/api/v1/orders/",
            {"role": "seller", "status": Order.STATUS_PAID},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["status"], Order.STATUS_PAID)

    def test_seller_ship_and_buyer_confirm_endpoints(self):
        created = self.create_order_via_api()
        order = Order.objects.get(id=created.data["id"])
        mark_paid(order.id)
        self.create_successful_payment(order)

        self.authenticate_seller()
        shipped = self.client.post(f"/api/v1/orders/{order.id}/ship/")
        self.assertEqual(shipped.status_code, status.HTTP_200_OK)

        self.authenticate_buyer()
        confirmed = self.client.post(f"/api/v1/orders/{order.id}/confirm-received/")
        self.assertEqual(confirmed.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_COMPLETED)

    def test_seller_cannot_ship_another_sellers_order(self):
        created = self.create_order_via_api()
        order = Order.objects.get(id=created.data["id"])
        mark_paid(order.id)
        other_user = User.objects.create_user(
            email="unrelated-seller@example.com",
            full_name="Unrelated Seller",
            password="StrongPass123!",
        )
        SellerProfile.objects.create(
            user=other_user,
            farm_name="Unrelated",
            state="Kano",
            lga="Nassarawa",
            address="1 Road",
            phone="+2348088888888",
            status=SellerProfile.STATUS_VERIFIED,
        )
        self.client.force_authenticate(other_user)

        response = self.client.post(f"/api/v1/orders/{order.id}/ship/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
