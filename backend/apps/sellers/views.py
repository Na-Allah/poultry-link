from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.sellers.models import SellerProfile
from apps.sellers.serializers import (
    SellerProfilePrivateSerializer,
    SellerProfilePublicSerializer,
    SellerProfileWriteSerializer,
)
from apps.sellers.services import create_seller_profile, update_seller_profile


class SellerProfileCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if hasattr(request.user, "seller_profile"):
            return Response(
                {"detail": "A seller profile already exists", "code": "seller_exists"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = SellerProfileWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = create_seller_profile(request.user, **serializer.validated_data)
        return Response(
            SellerProfilePrivateSerializer(profile).data,
            status=status.HTTP_201_CREATED,
        )


class SellerProfileMeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            profile = request.user.seller_profile
        except SellerProfile.DoesNotExist:
            return Response(
                {
                    "detail": "Seller profile not found",
                    "code": "seller_profile_not_found",
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(SellerProfilePrivateSerializer(profile).data)

    def patch(self, request):
        try:
            profile = request.user.seller_profile
        except SellerProfile.DoesNotExist:
            return Response(
                {
                    "detail": "Seller profile not found",
                    "code": "seller_profile_not_found",
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = SellerProfileWriteSerializer(
            profile, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        profile = update_seller_profile(profile, **serializer.validated_data)
        return Response(SellerProfilePrivateSerializer(profile).data)


class SellerProfilePublicView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, seller_id):
        profile = (
            SellerProfile.objects.filter(id=seller_id)
            .exclude(status=SellerProfile.STATUS_SUSPENDED)
            .first()
        )
        if not profile:
            return Response(
                {"detail": "Seller not found", "code": "seller_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(SellerProfilePublicSerializer(profile).data)
