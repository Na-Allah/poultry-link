from rest_framework.permissions import BasePermission


class IsOrderBuyer(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.buyer_id == request.user.id


class IsOrderSeller(BasePermission):
    def has_object_permission(self, request, view, obj):
        profile = getattr(request.user, "seller_profile", None)
        return profile is not None and obj.seller_id == profile.id
