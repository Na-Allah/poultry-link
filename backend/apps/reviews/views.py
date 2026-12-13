from typing import ClassVar

from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.reviews.models import Review
from apps.reviews.serializers import ReviewInputSerializer, ReviewSerializer
from apps.reviews.services import ReviewError, create_review


class OrderReviewView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def get(self, request, order_id):
        review = (
            Review.objects.select_related("buyer")
            .filter(order_id=order_id, buyer=request.user)
            .first()
        )
        if review is None:
            return Response(
                {"detail": "Review not found", "code": "review_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(ReviewSerializer(review).data)

    def post(self, request, order_id):
        serializer = ReviewInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            review = create_review(
                order_id,
                buyer_id=request.user.id,
                **serializer.validated_data,
            )
        except ReviewError as exc:
            not_found = str(exc) == "Order not found."
            return Response(
                {"detail": str(exc), "code": "review_invalid"},
                status=status.HTTP_404_NOT_FOUND
                if not_found
                else status.HTTP_400_BAD_REQUEST,
            )
        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


class SellerReviewListView(APIView):
    permission_classes: ClassVar = [AllowAny]

    def get(self, request, seller_id):
        reviews = (
            Review.objects.select_related("buyer")
            .filter(seller_id=seller_id)
            .order_by("-created_at")
        )
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(reviews, request)
        return paginator.get_paginated_response(ReviewSerializer(page, many=True).data)
