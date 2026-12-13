from rest_framework.permissions import BasePermission

from apps.sellers.models import SellerProfile


class IsVerifiedSeller(BasePermission):
    def has_permission(self, request, view):
        profile = getattr(request.user, "seller_profile", None)
        return bool(
            request.user
            and request.user.is_authenticated
            and profile
            and profile.status == SellerProfile.STATUS_VERIFIED
        )
