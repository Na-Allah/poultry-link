from decimal import Decimal

from django.db import transaction

from apps.orders.models import Order
from apps.reviews.models import Review
from apps.sellers.models import SellerProfile


class ReviewError(ValueError):
    pass


@transaction.atomic
def create_review(order_id, *, buyer_id, rating, comment=""):
    if rating < 1 or rating > 5:
        raise ReviewError("Rating must be between 1 and 5.")

    order = (
        Order.objects.select_for_update()
        .select_related("seller")
        .filter(id=order_id, buyer_id=buyer_id)
        .first()
    )
    if order is None:
        raise ReviewError("Order not found.")
    if order.status != Order.STATUS_COMPLETED:
        raise ReviewError("Only completed orders can be reviewed.")
    if Review.objects.filter(order=order).exists():
        raise ReviewError("This order has already been reviewed.")

    review = Review.objects.create(
        order=order,
        buyer_id=buyer_id,
        seller=order.seller,
        rating=rating,
        comment=comment.strip(),
    )
    seller = SellerProfile.objects.select_for_update().get(id=order.seller_id)
    total = (seller.rating_avg * seller.rating_count) + Decimal(rating)
    seller.rating_count += 1
    seller.rating_avg = (total / Decimal(seller.rating_count)).quantize(Decimal("0.01"))
    seller.save(update_fields=["rating_avg", "rating_count", "updated_at"])
    return review