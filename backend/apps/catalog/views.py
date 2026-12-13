from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.pagination import PageNumberPagination
from rest_framework import filters, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import Category, Listing
from apps.catalog.serializers import (
    CategorySerializer,
    ListingCreateUpdateSerializer,
    ListingImageSerializer,
    ListingPublicSerializer,
)
from apps.catalog.services import (
    add_listing_image,
    create_listing,
    delete_listing,
    update_listing,
)
from apps.sellers.permissions import IsVerifiedSeller
from apps.sellers.models import SellerProfile


class CategoryListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        categories = Category.objects.select_related("parent").all()
        return Response(CategorySerializer(categories, many=True).data)


class ListingListView(APIView):
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["category", "state", "seller"]
    search_fields = ["title", "description", "breed"]
    ordering_fields = ["price", "created_at", "title"]

    def get(self, request):
        queryset = Listing.objects.filter(
            status=Listing.STATUS_ACTIVE,
            seller__status=SellerProfile.STATUS_VERIFIED,
        ).select_related("seller", "category").prefetch_related("images")

        category = request.query_params.get("category")
        state = request.query_params.get("state")
        seller = request.query_params.get("seller")
        min_price = request.query_params.get("min_price")
        max_price = request.query_params.get("max_price")
        query = request.query_params.get("q", "").strip()
        ordering = request.query_params.get("ordering", "-created_at")

        if category:
            queryset = queryset.filter(category_id=category)
        if state:
            queryset = queryset.filter(state__iexact=state)
        if seller:
            queryset = queryset.filter(seller_id=seller)
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)
        if query:
            queryset = queryset.filter(
                Q(title__icontains=query)
                | Q(description__icontains=query)
                | Q(breed__icontains=query)
            )
        allowed_ordering = {"price", "-price", "created_at", "-created_at", "title", "-title"}
        if ordering not in allowed_ordering:
            ordering = "-created_at"
        queryset = queryset.order_by(ordering)

        page = PageNumberPagination()
        result_page = page.paginate_queryset(queryset, request)
        serializer = ListingPublicSerializer(
            result_page,
            many=True,
            context={"request": request},
        )
        return page.get_paginated_response(serializer.data)

    def post(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"detail": "Authentication credentials were not provided"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        permission = IsVerifiedSeller()
        if not permission.has_permission(request, self):
            return Response(
                {"detail": "A verified seller profile is required", "code": "seller_not_verified"},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = ListingCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        listing = create_listing(request.user.seller_profile, **serializer.validated_data)
        return Response(
            ListingPublicSerializer(listing, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class ListingDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, listing_id):
        listing = (
            Listing.objects.filter(
                id=listing_id,
                status=Listing.STATUS_ACTIVE,
                seller__status=SellerProfile.STATUS_VERIFIED,
            )
            .select_related("seller", "category")
            .prefetch_related("images")
            .first()
        )
        if not listing:
            return Response(
                {"detail": "Listing not found", "code": "listing_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(ListingPublicSerializer(listing, context={"request": request}).data)

    def patch(self, request, listing_id):
        if not request.user.is_authenticated:
            return Response(
                {"detail": "Authentication credentials were not provided"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        try:
            profile = request.user.seller_profile
        except SellerProfile.DoesNotExist:
            return Response(
                {"detail": "Listing not found", "code": "listing_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        listing = Listing.objects.filter(id=listing_id, seller=profile).prefetch_related("images").first()
        if not listing:
            return Response(
                {"detail": "Listing not found", "code": "listing_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ListingCreateUpdateSerializer(listing, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        listing = update_listing(listing, **serializer.validated_data)
        return Response(ListingPublicSerializer(listing, context={"request": request}).data)

    def delete(self, request, listing_id):
        if not request.user.is_authenticated:
            return Response(
                {"detail": "Authentication credentials were not provided"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        try:
            profile = request.user.seller_profile
        except SellerProfile.DoesNotExist:
            return Response(
                {"detail": "Listing not found", "code": "listing_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        listing = Listing.objects.filter(id=listing_id, seller=profile).first()
        if not listing:
            return Response(
                {"detail": "Listing not found", "code": "listing_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        delete_listing(listing)
        return Response(status=status.HTTP_204_NO_CONTENT)


class SellerListingListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            profile = request.user.seller_profile
        except SellerProfile.DoesNotExist:
            return Response(
                {"detail": "Seller profile not found", "code": "seller_profile_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        listings = Listing.objects.filter(seller=profile).select_related("category").prefetch_related("images")
        page = PageNumberPagination()
        result_page = page.paginate_queryset(listings, request)
        serializer = ListingPublicSerializer(
            result_page,
            many=True,
            context={"request": request},
        )
        return page.get_paginated_response(serializer.data)

    def post(self, request):
        permission = IsVerifiedSeller()
        if not permission.has_permission(request, self):
            return Response(
                {"detail": "A verified seller profile is required", "code": "seller_not_verified"},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = ListingCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        listing = create_listing(request.user.seller_profile, **serializer.validated_data)
        return Response(
            ListingPublicSerializer(listing, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class ListingOwnerView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_listing(self, request, listing_id):
        try:
            profile = request.user.seller_profile
        except SellerProfile.DoesNotExist:
            return None
        return Listing.objects.filter(id=listing_id, seller=profile).prefetch_related("images").first()

    def patch(self, request, listing_id):
        listing = self._get_listing(request, listing_id)
        if not listing:
            return Response(
                {"detail": "Listing not found", "code": "listing_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ListingCreateUpdateSerializer(listing, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        listing = update_listing(listing, **serializer.validated_data)
        return Response(ListingPublicSerializer(listing, context={"request": request}).data)

    def delete(self, request, listing_id):
        listing = self._get_listing(request, listing_id)
        if not listing:
            return Response(
                {"detail": "Listing not found", "code": "listing_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        delete_listing(listing)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ListingImageView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, listing_id):
        try:
            profile = request.user.seller_profile
        except SellerProfile.DoesNotExist:
            return Response(
                {"detail": "Listing not found", "code": "listing_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        listing = Listing.objects.filter(id=listing_id, seller=profile).first()
        if not listing:
            return Response(
                {"detail": "Listing not found", "code": "listing_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        image = request.FILES.get("image")
        if not image:
            return Response(
                {"detail": "An image file is required", "code": "image_required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            listing_image = add_listing_image(listing, image)
        except ValueError as exc:
            return Response(
                {"detail": str(exc), "code": "invalid_image"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            ListingImageSerializer(listing_image, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )
