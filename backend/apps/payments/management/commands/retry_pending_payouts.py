from django.core.management.base import BaseCommand

from apps.payments.services import retry_pending_payouts


class Command(BaseCommand):
    help = "Retry failed payouts and start payouts with newly configured bank details"

    def handle(self, *args, **options):
        count = retry_pending_payouts()
        self.stdout.write(self.style.SUCCESS(f"Checked {count} payout(s)."))
