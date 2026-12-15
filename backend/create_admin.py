
import os
import django

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings"  # Replace with your actual settings module
)

django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

email = os.environ.get("DJANGO_SUPERUSER_EMAIL")
password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")
full_name = os.environ.get("DJANGO_SUPERUSER_FULL_NAME", "Administrator")

if not email or not password:
    print("Superuser credentials not configured. Skipping.")
else:
    email = email.strip().lower()

    user = User.objects.filter(email=email).first()

    if user:
        print("User already exists. No changes made.")
    else:
        User.objects.create_superuser(
            email=email,
            password=password,
            full_name=full_name,
        )
        print(f"Superuser created: {email}")
