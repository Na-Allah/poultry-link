from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.catalog.models import Listing
from apps.orders.models import Order, OrderItem
from apps.sellers.models import SellerProfile


class OrderValidationError(ValueError):
    pass


def _platform_fee(subtotal):
    percentage = Decimal(str(getattr(settings, "PLATFORM_FEE_PERCENT", "5")))
    fee = (subtotal * percentage / Decimal(100)).quantize(Decimal("0.01"))
    return fee


@transaction.atomic
def create_order(
    buyer,
    *,
    items,
    delivery_method,
    delivery_address,
    delivery_state,
    delivery_lga,
    buyer_phone,
):
    if not (buyer.is_email_verified or buyer.is_phone_verified):
        raise OrderValidationError("A verified account is required to place an order.")

    listing_ids = [item["listing"] for item in items]
    listings = {
        listing.id: listing
        for listing in Listing.objects.select_for_update()
        .select_related("seller")
        .filter(
            id__in=listing_ids,
            status=Listing.STATUS_ACTIVE,
            seller__status=SellerProfile.STATUS_VERIFIED,
        )
    }

    if len(listings) != len(set(listing_ids)):
        raise OrderValidationError("One or more listings are unavailable.")

    seller_ids = {listing.seller_id for listing in listings.values()}
    if len(seller_ids) != 1:
        raise OrderValidationError("An order must contain listings from one seller.")

    seller = listings[next(iter(listings))].seller
    if seller.user_id == buyer.id:
        raise OrderValidationError("You cannot order from your own listing.")

    subtotal = Decimal("0.00")
    reservations = []
    for item in items:
        listing = listings[item["listing"]]
        quantity = item["quantity"]
        if quantity < listing.min_order_qty:
            raise OrderValidationError(
                f"Minimum order quantity for {listing.title} is {listing.min_order_qty}."
            )
        if quantity > listing.quantity_available:
            raise OrderValidationError(
                f"Not enough stock available for {listing.title}."
            )
        line_total = (listing.price * quantity).quantize(Decimal("0.01"))
        subtotal += line_total
        reservations.append((listing, quantity, line_total))

    platform_fee = _platform_fee(subtotal)
    total = subtotal
    order = Order.objects.create(
        buyer=buyer,
        seller=seller,
        subtotal=subtotal,
        platform_fee=platform_fee,
        total=total,
        delivery_method=delivery_method,
        delivery_address=delivery_address.strip(),
        delivery_state=delivery_state.strip(),
        delivery_lga=delivery_lga.strip(),
        buyer_phone=buyer_phone.strip(),
        expires_at=timezone.now() + timedelta(minutes=30),
    )

    for listing, quantity, line_total in reservations:
        listing.quantity_available -= quantity
        if listing.quantity_available == 0:
            listing.status = Listing.STATUS_SOLD_OUT
        listing.save(update_fields=["quantity_available", "status", "updated_at"])
        OrderItem.objects.create(
            order=order,
            listing=listing,
            title_snapshot=listing.title,
            unit_price=listing.price,
            quantity=quantity,
            line_total=line_total,
        )
    return order


@transaction.atomic
def mark_paid(order_id):
    order = (
        Order.objects.select_for_update()
        .select_related("buyer", "seller")
        .get(id=order_id)
    )
    if order.status != Order.STATUS_PENDING_PAYMENT:
        raise OrderValidationError("Only pending-payment orders can be marked paid.")
    order.status = Order.STATUS_PAID
    order.paid_at = timezone.now()
    order.save(update_fields=["status", "paid_at", "updated_at"])
    return order


@transaction.atomic
def cancel_order(order_id):
    order = (
        Order.objects.select_for_update()
        .select_related("buyer", "seller")
        .prefetch_related("items")
        .get(id=order_id)
    )
    if order.status != Order.STATUS_PENDING_PAYMENT:
        raise OrderValidationError("Only pending-payment orders can be cancelled.")
    _restore_stock(order)
    order.status = Order.STATUS_CANCELLED
    order.save(update_fields=["status", "updated_at"])
    return order


@transaction.atomic
def ship_order(order_id):
    order = (
        Order.objects.select_for_update()
        .select_related("buyer", "seller")
        .get(id=order_id)
    )
    if order.status != Order.STATUS_PAID:
        raise OrderValidationError("Only paid orders can be shipped.")
    now = timezone.now()
    order.status = Order.STATUS_SHIPPED
    order.shipped_at = now
    order.auto_confirm_at = now + timedelta(hours=72)
    order.save(update_fields=["status", "shipped_at", "auto_confirm_at", "updated_at"])
    return order


def confirm_received(order_id):
    with transaction.atomic():
        order = (
            Order.objects.select_for_update()
            .select_related("buyer", "seller")
            .get(id=order_id)
        )
        if order.status != Order.STATUS_SHIPPED:
            raise OrderValidationError("Only shipped orders can be confirmed.")
        order.status = Order.STATUS_COMPLETED
        order.delivered_confirmed_at = timezone.now()
        order.save(update_fields=["status", "delivered_confirmed_at", "updated_at"])
    from apps.payments.services import release_to_seller

    release_to_seller(order.id)
    return order


def auto_confirm_shipped_orders(now=None):
    now = now or timezone.now()
    order_ids = list(
        Order.objects.filter(
            status=Order.STATUS_SHIPPED,
            auto_confirm_at__isnull=False,
            auto_confirm_at__lte=now,
        ).values_list("id", flat=True)
    )
    confirmed = 0
    for order_id in order_ids:
        try:
            confirm_received(order_id)
        except OrderValidationError:
            continue
        confirmed += 1
    return confirmed


@transaction.atomic
def mark_refunded(order_id):
    order = Order.objects.select_for_update().prefetch_related("items").get(id=order_id)
    if order.status not in (
        Order.STATUS_PAID,
        Order.STATUS_SHIPPED,
        Order.STATUS_DISPUTED,
        Order.STATUS_COMPLETED,
    ):
        raise OrderValidationError("This order cannot be refunded.")
    if order.status == Order.STATUS_PAID:
        _restore_stock(order)
    order.status = Order.STATUS_REFUNDED
    order.save(update_fields=["status", "updated_at"])
    return order


@transaction.atomic
def complete_disputed_order(order_id):
    order = Order.objects.select_for_update().get(id=order_id)
    if order.status != Order.STATUS_DISPUTED:
        raise OrderValidationError("Only disputed orders can be resolved to completion.")
    order.status = Order.STATUS_COMPLETED
    order.delivered_confirmed_at = timezone.now()
    order.save(
        update_fields=["status", "delivered_confirmed_at", "updated_at"]
    )
    return order


def _restore_stock(order):
    listing_ids = [item.listing_id for item in order.items.all()]
    listings = {
        listing.id: listing
        for listing in Listing.objects.select_for_update().filter(id__in=listing_ids)
    }
    for item in order.items.all():
        listing = listings[item.listing_id]
        listing.quantity_available += item.quantity
        if listing.status == Listing.STATUS_SOLD_OUT:
            listing.status = Listing.STATUS_ACTIVE
        listing.save(update_fields=["quantity_available", "status", "updated_at"])


@transaction.atomic
def expire_unpaid_orders(now=None):
    now = now or timezone.now()
    expired = list(
        Order.objects.select_for_update()
        .filter(
            status=Order.STATUS_PENDING_PAYMENT,
            expires_at__isnull=False,
            expires_at__lte=now,
        )
        .prefetch_related("items")
    )
    for order in expired:
        _restore_stock(order)
        order.status = Order.STATUS_CANCELLED
        order.save(update_fields=["status", "updated_at"])
    return len(expired)
