import secrets
import uuid
from typing import ClassVar

from django.db import models
from django.db.models import Q

from apps.accounts.models import User
from apps.catalog.models import Listing
from apps.sellers.models import SellerProfile


class Order(models.Model):
    STATUS_PENDING_PAYMENT = "PENDING_PAYMENT"
    STATUS_PAID = "PAID"
    STATUS_SHIPPED = "SHIPPED"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_CANCELLED = "CANCELLED"
    STATUS_DISPUTED = "DISPUTED"
    STATUS_REFUNDED = "REFUNDED"
    STATUS_CHOICES: ClassVar = [
        (STATUS_PENDING_PAYMENT, "Pending payment"),
        (STATUS_PAID, "Paid"),
        (STATUS_SHIPPED, "Shipped"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_CANCELLED, "Cancelled"),
        (STATUS_DISPUTED, "Disputed"),
        (STATUS_REFUNDED, "Refunded"),
    ]

    DELIVERY_PICKUP = "pickup"
    DELIVERY_SELLER = "seller_delivery"
    DELIVERY_METHOD_CHOICES: ClassVar = [
        (delivery_method, delivery_method.replace("_", " ").title())
        for delivery_method in (DELIVERY_PICKUP, DELIVERY_SELLER)
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=20, unique=True)
    buyer = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    seller = models.ForeignKey(
        SellerProfile,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING_PAYMENT,
    )
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    platform_fee = models.DecimalField(max_digits=12, decimal_places=2)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    delivery_method = models.CharField(
        max_length=20,
        choices=DELIVERY_METHOD_CHOICES,
    )
    delivery_address = models.CharField(max_length=255)
    delivery_state = models.CharField(max_length=100)
    delivery_lga = models.CharField(max_length=100)
    buyer_phone = models.CharField(max_length=20)
    paid_at = models.DateTimeField(null=True, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_confirmed_at = models.DateTimeField(null=True, blank=True)
    auto_confirm_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering: ClassVar = ["-created_at"]
        indexes: ClassVar = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["buyer", "status"]),
            models.Index(fields=["seller", "status"]),
        ]
        constraints: ClassVar = [
            models.CheckConstraint(
                condition=Q(subtotal__gte=0),
                name="orders_subtotal_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(platform_fee__gte=0),
                name="orders_platform_fee_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(total__gte=0),
                name="orders_total_nonnegative",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = f"PL-{secrets.token_hex(5).upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.reference


class OrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
    )
    listing = models.ForeignKey(
        Listing,
        on_delete=models.PROTECT,
        related_name="order_items",
    )
    title_snapshot = models.CharField(max_length=160)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField()
    line_total = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints: ClassVar = [
            models.UniqueConstraint(
                fields=["order", "listing"],
                name="orders_unique_listing_per_order",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gte=1),
                name="orders_item_quantity_positive",
            ),
        ]
