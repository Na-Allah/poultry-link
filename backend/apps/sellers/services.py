from django.db import transaction

from apps.sellers.models import SellerProfile


def create_seller_profile(user, **profile_data):
    if hasattr(user, "seller_profile"):
        raise ValueError("A seller profile already exists")
    return SellerProfile.objects.create(
        user=user, status=SellerProfile.STATUS_PENDING, **profile_data
    )


@transaction.atomic
def update_seller_profile(profile, **profile_data):
    allowed = {
        "farm_name",
        "description",
        "state",
        "lga",
        "address",
        "phone",
    }
    for field, value in profile_data.items():
        if field in allowed:
            setattr(profile, field, value)
    profile.save(update_fields=[field for field in allowed if field in profile_data])
    return profile


def get_seller_bank_setup_data(profile_id):
    profile = SellerProfile.objects.select_related("user").get(id=profile_id)
    return {
        "status": profile.status,
        "full_name": profile.user.full_name,
        "farm_name": profile.farm_name,
    }


@transaction.atomic
def update_seller_bank_details(profile_id, **bank_details):
    profile = SellerProfile.objects.select_for_update().get(id=profile_id)
    if profile.status != SellerProfile.STATUS_VERIFIED:
        raise ValueError("Only verified sellers can add payout bank details.")
    allowed = {
        "bank_name",
        "bank_code",
        "account_number",
        "account_name",
        "paystack_recipient_code",
    }
    for field, value in bank_details.items():
        if field in allowed:
            setattr(profile, field, value)
    profile.save(
        update_fields=[field for field in allowed if field in bank_details]
        + ["updated_at"]
    )
    return profile
