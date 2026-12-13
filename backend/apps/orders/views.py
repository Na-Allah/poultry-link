from typing import ClassVar

from django.db.models import Q
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.orders.models import Order
from apps.orders.serializers import OrderCreateSerializer, OrderSerializer
from apps.orders.services import (
    OrderValidationError,
    cancel_order,
    confirm_received,
    create_order,
    ship_order,
)


class OrderListCreateView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def get(self, request):
        role = request.query_params.get("role", "buyer")
        queryset = (
            Order.objects.select_related("buyer", "seller")
            .prefetch_related("items")
            .order_by("-created_at")
        )
        if role == "seller":
            profile = getattr(request.user, "seller_profile", None)
            if profile is None:
                return Response(
                    {
                        "detail": "Seller profile not found",
                        "code": "seller_profile_not_found",
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )
            queryset = queryset.filter(seller=profile)
        else:
            queryset = queryset.filter(buyer=request.user)

        order_status = request.query_params.get("status")
        if order_status:
            valid_statuses = {value for value, _ in Order.STATUS_CHOICES}
            if order_status not in valid_statuses:
                return Response(
                    {"status": "Invalid order status."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            queryset = queryset.filter(status=order_status)

        paginator = PageNumberPagination()
        result = paginator.paginate_queryset(queryset, request)
        return paginator.get_paginated_response(
            OrderSerializer(result, many=True, context={"request": request}).data
        )

    def post(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = create_order(request.user, **serializer.validated_data)
        except OrderValidationError as exc:
            return Response(
                {"detail": str(exc), "code": "order_invalid"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            OrderSerializer(order, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class OrderDetailView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def get(self, request, order_id):
        order = (
            Order.objects.filter(Q(buyer=request.user) | Q(seller__user=request.user))
            .filter(id=order_id)
            .select_related("buyer", "seller")
            .prefetch_related("items")
            .first()
        )
        if not order:
            return Response(
                {"detail": "Order not found", "code": "order_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(OrderSerializer(order, context={"request": request}).data)


class OrderCancelView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def post(self, request, order_id):
        order = Order.objects.filter(id=order_id, buyer=request.user).first()
        if not order:
            return Response(
                {"detail": "Order not found", "code": "order_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        try:
            order = cancel_order(order.id)
        except (Order.DoesNotExist, OrderValidationError) as exc:
            return Response(
                {"detail": str(exc), "code": "order_cancel_invalid"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(OrderSerializer(order, context={"request": request}).data)


class OrderShipView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def post(self, request, order_id):
        profile = getattr(request.user, "seller_profile", None)
        if profile is None:
            return Response(
                {"detail": "Order not found", "code": "order_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        order = Order.objects.filter(id=order_id, seller=profile).first()
        if not order:
            return Response(
                {"detail": "Order not found", "code": "order_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        try:
            order = ship_order(order.id)
        except (Order.DoesNotExist, OrderValidationError) as exc:
            return Response(
                {"detail": str(exc), "code": "order_ship_invalid"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(OrderSerializer(order, context={"request": request}).data)


class OrderConfirmReceivedView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def post(self, request, order_id):
        order = Order.objects.filter(id=order_id, buyer=request.user).first()
        if not order:
            return Response(
                {"detail": "Order not found", "code": "order_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        try:
            order = confirm_received(order.id)
        except (Order.DoesNotExist, OrderValidationError) as exc:
            return Response(
                {"detail": str(exc), "code": "order_confirm_invalid"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(OrderSerializer(order, context={"request": request}).data)
