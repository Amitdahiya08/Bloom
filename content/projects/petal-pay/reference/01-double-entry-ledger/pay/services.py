"""
Petal Pay's business rules. Views call these; these call the ledger.

Nothing here knows about HTTP.
"""
from pay.ledger import post_journal
from pay.models import Journal, Wallet

BANK_WALLET = "bank"


class InvalidAmount(Exception):
    """Amounts are whole, positive numbers of paise."""


def system_wallet(name: str) -> Wallet:
    """The ledger's own wallets (like "bank") are created the first time they are needed."""
    wallet, _ = Wallet.objects.get_or_create(name=name, kind=Wallet.Kind.SYSTEM)
    return wallet


def require_positive(amount: int) -> None:
    if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
        raise InvalidAmount("Amounts must be a whole, positive number of paise.")


def top_up(wallet: Wallet, amount: int, *, reference: str | None = None) -> Journal:
    """Money arrives from outside (the bank) into a user's wallet."""
    require_positive(amount)
    bank = system_wallet(BANK_WALLET)
    return post_journal("topup", [(bank, -amount), (wallet, amount)], memo=f"Top-up for {wallet.name}", reference=reference)
