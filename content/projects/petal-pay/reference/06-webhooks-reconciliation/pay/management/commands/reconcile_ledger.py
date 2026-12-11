"""
Prove the ledger balances. Run it on a schedule (every night) and after any incident.

    uv run python manage.py reconcile_ledger

Exits with an error (status 1) when anything is off, so a scheduler can alert someone.
"""
from django.core.management.base import BaseCommand, CommandError

from pay.reconciliation import reconcile


class Command(BaseCommand):
    help = "Check that every journal balances and every cached wallet balance matches its entries."

    def handle(self, *args, **options) -> None:
        report = reconcile()
        self.stdout.write(f"Checked {report.journals_checked} journals and {report.wallets_checked} wallets.")
        for journal_id in report.unbalanced_journals:
            self.stdout.write(f"  journal {journal_id}: entries do not add up to 0")
        for drift in report.drifted_wallets:
            self.stdout.write(
                f"  wallet {drift['wallet']} ({drift['name']}): cached {drift['cached']}, entries say {drift['from_entries']}"
            )
        if not report.ok:
            raise CommandError(f"Ledger does NOT balance (ledger total {report.ledger_total} paise). See the lines above.")
        self.stdout.write(self.style.SUCCESS("Ledger balanced: every journal adds up to 0 and no wallet has drifted."))
