"""
Give Petal Pay a few wallets with money in them, so you have something to move.

    uv run python manage.py seed_pay

It creates wallets for Mina, Tara and Asha and tops each one up once. Running it
twice is safe: each top-up carries a reference ("seed:Mina"), and a reference is
used at most once, so nothing is credited twice.
It needs the ledger from the first stage (models plus services.top_up).
"""
from django.core.management.base import BaseCommand

STARTING_BALANCES = {"Mina": 250_000, "Tara": 120_000, "Asha": 80_000}  # paise


class Command(BaseCommand):
    help = "Create sample wallets with starting balances."

    def handle(self, *args, **options) -> None:
        from pay.models import Journal, Wallet
        from pay.services import top_up

        for name, paise in STARTING_BALANCES.items():
            wallet, _ = Wallet.objects.get_or_create(name=name, kind="user")
            reference = f"seed:{name}"
            if not Journal.objects.filter(reference=reference).exists():
                top_up(wallet, paise, reference=reference)
            self.stdout.write(f"{name}: wallet {wallet.pk}")
        self.stdout.write(self.style.SUCCESS("Petal Pay is ready. Open /api/pay/wallets/"))
