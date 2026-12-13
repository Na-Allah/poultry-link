import uuid

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.db.models import Q


class UserManager(BaseUserManager):
    def create_user(
        self,
        identifier=None,
        password=None,
        email=None,
        phone=None,
        full_name="",
        **extra_fields,
    ):
        identifier = (identifier or email or phone or "").strip()
        if not identifier:
            raise ValueError("An email or phone number is required")

        if "@" in identifier:
            email = identifier.lower()
            phone = None
        else:
            phone = identifier
            email = None

        if email is None:
            email = extra_fields.pop("email", None)
        if phone is None:
            phone = extra_fields.pop("phone", None)

        user = self.model(
            email=email.lower() if email else None,
            phone=phone,
            full_name=full_name,
            **extra_fields,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, identifier=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        email = (
            identifier
            if identifier and "@" in identifier
            else extra_fields.pop("email", None)
        )
        if not email:
            raise ValueError("Superusers require an email")
        return self.create_user(email=email, password=password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, null=True, blank=True)
    phone = models.CharField(max_length=20, unique=True, null=True, blank=True)
    full_name = models.CharField(max_length=150)
    is_email_verified = models.BooleanField(default=False)
    is_phone_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(email__isnull=False) | Q(phone__isnull=False),
                name="accounts_user_has_email_or_phone",
            )
        ]

    def __str__(self):
        return self.email or self.phone or str(self.id)


class OTP(models.Model):
    CHANNEL_EMAIL = "email"
    CHANNEL_PHONE = "phone"
    PURPOSE_VERIFY = "verify"
    PURPOSE_RESET = "reset"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="otps")
    channel = models.CharField(
        max_length=10, choices=[(CHANNEL_EMAIL, "Email"), (CHANNEL_PHONE, "Phone")]
    )
    code_hash = models.CharField(max_length=128)
    purpose = models.CharField(
        max_length=10, choices=[(PURPOSE_VERIFY, "Verify"), (PURPOSE_RESET, "Reset")]
    )
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
