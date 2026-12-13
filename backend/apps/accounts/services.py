import logging
import secrets
import urllib.parse
import urllib.request
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import check_password, make_password
from django.core.mail import send_mail
from django.db import models as django_models
from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import OTP, User

logger = logging.getLogger(__name__)


def normalize_identifier(identifier):
    identifier = (identifier or "").strip()
    if "@" in identifier:
        return identifier.lower()
    digits = "".join(char for char in identifier if char.isdigit())
    if digits.startswith("234"):
        return "+" + digits
    if digits.startswith("0"):
        return "+234" + digits[1:]
    if digits:
        return "+" + digits
    return identifier


def _send_otp(identifier, code, channel):
    message = f"Your Poultry Link code is {code}. It expires in 10 minutes."
    if channel == OTP.CHANNEL_EMAIL:
        if settings.DEBUG:
            print(f"[Poultry Link OTP] {identifier}: {code}")
        send_mail(
            "Poultry Link verification code",
            message,
            settings.DEFAULT_FROM_EMAIL,
            [identifier],
            fail_silently=False,
        )
        return

    if not settings.DEBUG:
        _send_sms(identifier, message)
    else:
        print(f"[Poultry Link OTP] {identifier}: {code}")


def _send_sms(identifier, message):
    api_key = settings.TERMII_API_KEY
    sender = settings.TERMII_SENDER_ID
    if not api_key:
        logger.warning("SMS requested without TERMII_API_KEY")
        return
    payload = urllib.parse.urlencode(
        {
            "api_key": api_key,
            "to": identifier,
            "from": sender,
            "sms": message,
            "type": "plain",
            "channel": "generic",
        }
    ).encode()
    urllib.request.urlopen(
        urllib.request.Request(
            "https://v3.api.termii.com/api/sms/send",
            data=payload,
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        ),
        timeout=5,
    )


def _notify_contact_change(identifier, channel):
    message = (
        "Your Poultry Link account contact details were changed. "
        "If you did not make this change, reset your password immediately."
    )
    if channel == OTP.CHANNEL_EMAIL:
        send_mail(
            "Poultry Link account contact changed",
            message,
            settings.DEFAULT_FROM_EMAIL,
            [identifier],
            fail_silently=False,
        )
    elif settings.DEBUG:
        print(f"[Poultry Link account notice] {identifier}: {message}")
    else:
        _send_sms(identifier, message)


def create_otp(user, channel, purpose):
    cutoff = timezone.now() - timedelta(hours=1)
    sent_count = OTP.objects.filter(
        user=user, channel=channel, purpose=purpose, created_at__gte=cutoff
    ).count()
    if sent_count >= 3:
        raise ValueError("Too many OTP requests")

    OTP.objects.filter(
        user=user, channel=channel, purpose=purpose, used_at__isnull=True
    ).update(used_at=timezone.now())
    code = f"{secrets.randbelow(1_000_000):06d}"
    otp = OTP.objects.create(
        user=user,
        channel=channel,
        code_hash=make_password(code),
        purpose=purpose,
        expires_at=timezone.now() + timedelta(minutes=10),
    )
    identifier = user.email if channel == OTP.CHANNEL_EMAIL else user.phone
    _send_otp(identifier, code, channel)
    return otp


def register_user(full_name, email=None, phone=None, password=None):
    identifier = normalize_identifier(email or phone)
    if not identifier:
        raise ValueError("Email or phone is required")
    if not password:
        raise ValueError("Password is required")

    normalized_email = identifier if "@" in identifier else None
    normalized_phone = identifier if "@" not in identifier else None

    with transaction.atomic():
        existing = User.objects.filter(
            django_models.Q(email=normalized_email)
            if normalized_email
            else django_models.Q(phone=normalized_phone)
        ).first()
        if existing:
            user = existing
        else:
            user = User.objects.create_user(
                email=normalized_email,
                phone=normalized_phone,
                full_name=full_name,
                password=password,
            )

    channel = OTP.CHANNEL_EMAIL if normalized_email else OTP.CHANNEL_PHONE
    if (channel == OTP.CHANNEL_EMAIL and not user.is_email_verified) or (
        channel == OTP.CHANNEL_PHONE and not user.is_phone_verified
    ):
        create_otp(user, channel, OTP.PURPOSE_VERIFY)
    return user


def verify_otp(identifier, code, purpose):
    identifier = normalize_identifier(identifier)
    lookup = {"email": identifier} if "@" in identifier else {"phone": identifier}
    channel = OTP.CHANNEL_EMAIL if "@" in identifier else OTP.CHANNEL_PHONE
    user = User.objects.filter(**lookup).first()
    if not user:
        raise ValueError("Invalid or expired code")

    otp = (
        OTP.objects.filter(
            user=user,
            channel=channel,
            purpose=purpose,
            used_at__isnull=True,
        )
        .order_by("-created_at")
        .first()
    )
    if not otp or otp.expires_at <= timezone.now() or otp.attempts >= 5:
        raise ValueError("Invalid or expired code")

    if not check_password(code, otp.code_hash):
        otp.attempts += 1
        if otp.attempts >= 5:
            otp.used_at = timezone.now()
        otp.save(update_fields=["attempts", "used_at", "updated_at"])
        raise ValueError("Invalid or expired code")

    otp.used_at = timezone.now()
    otp.save(update_fields=["used_at", "updated_at"])

    if purpose == OTP.PURPOSE_VERIFY:
        if otp.channel == OTP.CHANNEL_EMAIL:
            user.is_email_verified = True
        else:
            user.is_phone_verified = True
        user.save(
            update_fields=["is_email_verified", "is_phone_verified", "updated_at"]
        )
    return user


def resend_otp(identifier, purpose=OTP.PURPOSE_VERIFY):
    identifier = normalize_identifier(identifier)
    lookup = {"email": identifier} if "@" in identifier else {"phone": identifier}
    user = User.objects.filter(**lookup).first()
    if not user:
        return
    channel = OTP.CHANNEL_EMAIL if "@" in identifier else OTP.CHANNEL_PHONE
    try:
        create_otp(user, channel, purpose)
    except ValueError:
        return


def login_user(identifier, password):
    identifier = normalize_identifier(identifier)
    user = authenticate(identifier=identifier, password=password)
    if not user:
        raise ValueError("Invalid identifier or password")
    verified = user.is_email_verified if "@" in identifier else user.is_phone_verified
    if not verified:
        raise ValueError("Account is not verified")
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


def reset_password(identifier, code, new_password):
    user = verify_otp(identifier, code, OTP.PURPOSE_RESET)
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)
    return user


def update_user_profile(user, profile_data):
    with transaction.atomic():
        user = User.objects.select_for_update().get(pk=user.pk)
        contact_changes = []

        for field, channel, verified_field in (
            ("email", OTP.CHANNEL_EMAIL, "is_email_verified"),
            ("phone", OTP.CHANNEL_PHONE, "is_phone_verified"),
        ):
            if field not in profile_data:
                continue
            new_value = profile_data[field]
            old_value = getattr(user, field)
            if new_value == old_value:
                continue
            contact_changes.append(
                (field, channel, verified_field, old_value, new_value)
            )

        if contact_changes and not user.check_password(
            profile_data.get("current_password", "")
        ):
            raise ValueError("Enter your current password to change email or phone.")

        for field, channel, verified_field, old_value, new_value in contact_changes:
            if (
                new_value
                and User.objects.filter(**{field: new_value})
                .exclude(pk=user.pk)
                .exists()
            ):
                raise ValueError(f"This {field} is already in use.")
            setattr(user, field, new_value)
            setattr(user, verified_field, False)

        if user.email is None and user.phone is None:
            raise ValueError("Email or phone is required.")
        if "full_name" in profile_data:
            user.full_name = profile_data["full_name"]
        user.save()

        verification_required = []
        for field, channel, _, old_value, new_value in contact_changes:
            if old_value:
                _notify_contact_change(old_value, channel)
            if new_value:
                create_otp(user, channel, OTP.PURPOSE_VERIFY)
                verification_required.append(new_value)

        if contact_changes:
            for token in OutstandingToken.objects.filter(user=user):
                BlacklistedToken.objects.get_or_create(token=token)

    return user, verification_required, bool(contact_changes)
