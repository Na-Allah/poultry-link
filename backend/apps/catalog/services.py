import io
import uuid
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from PIL import Image, ImageOps

from apps.catalog.models import Listing, ListingImage


ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_SIZE = 5 * 1024 * 1024
MAX_LISTING_IMAGES = 6


def create_listing(profile, **listing_data):
    if profile.status != "verified":
        raise ValueError("A verified seller profile is required")
    with transaction.atomic():
        listing = Listing.objects.create(seller=profile, **listing_data)
    return listing


@transaction.atomic
def update_listing(listing, **listing_data):
    for field, value in listing_data.items():
        setattr(listing, field, value)
    listing.save(update_fields=[*listing_data.keys(), "updated_at"])
    return listing


@transaction.atomic
def delete_listing(listing):
    listing.delete()


def add_listing_image(listing, uploaded_file: UploadedFile):
    if listing.images.count() >= MAX_LISTING_IMAGES:
        raise ValueError("A listing can have at most 6 images")
    if uploaded_file.size > MAX_IMAGE_SIZE:
        raise ValueError("Image must not exceed 5 MB")
    if uploaded_file.content_type not in ALLOWED_IMAGE_TYPES:
        raise ValueError("Only JPEG, PNG and WebP images are allowed")
    extension = Path(uploaded_file.name).suffix.lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Image extension is not allowed")

    try:
        uploaded_file.seek(0)
        image = Image.open(uploaded_file)
        image.verify()
        uploaded_file.seek(0)
        image = Image.open(uploaded_file)
        image = ImageOps.exif_transpose(image).convert("RGB")
    except Exception as exc:
        raise ValueError("The uploaded file is not a valid image") from exc

    output = io.BytesIO()
    image.save(output, format="JPEG", quality=85, optimize=True)
    output.seek(0)

    relative_directory = Path("listings") / str(listing.id)
    absolute_directory = Path(settings.MEDIA_ROOT) / relative_directory
    absolute_directory.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.jpg"
    absolute_path = absolute_directory / filename
    absolute_path.write_bytes(output.read())

    url = f"{settings.MEDIA_URL.rstrip('/')}/{(relative_directory / filename).as_posix()}"
    position = listing.images.count()
    return ListingImage.objects.create(listing=listing, url=url, position=position)
