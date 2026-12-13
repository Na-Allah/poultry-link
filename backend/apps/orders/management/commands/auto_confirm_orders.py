from django.core.management.base import BaseCommand

from apps.orders.services import auto_confirm_shipped_orders


class Command(BaseCommand):
    help = "Complete shipped orders past their 72-hour confirmation deadline"

    def handle(self, *args, **options):
        count = auto_confirm_shipped_orders()
        self.stdout.write(self.style.SUCCESS(f"Auto-confirmed {count} order(s)."))
