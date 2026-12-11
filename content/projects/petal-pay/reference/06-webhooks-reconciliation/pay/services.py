"""
Petal Pay's business rules. Views call these; these call the ledger.

Nothing here knows about HTTP.
"""
from datetime import datetime

from django.db import IntegrityError, transaction
from django.utils import timezone

from pay.fraud import FraudEngine, TransferAttempt, default_engine
from pay.ledger import post_journal
from pay.models import Journal, Wallet
from pay.outbox import record_event

BANK_WALLET = "bank"


class InvalidAmount(Exception):
    """Amounts are whole, positive numbers of paise."""


class InsufficientFunds(Exception):
    """The sender's wallet does not hold enough money."""


class SameWallet(Exception):
    """A wallet cannot send money to itself."""


class TransferBlocked(Exception):
    """A fraud rule stopped the transfer. Its code is in exc.rule."""

    def __init__(self, rule: str) -> None:
        super().__init__(f"This transfer was blocked by the {rule} rule.")
        self.rule = rule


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
    with transaction.atomic():
        journal = post_journal("topup", [(bank, -amount), (wallet, amount)], memo=f"Top-up for {wallet.name}", reference=reference)
        record_event("wallet.topped_up", key=wallet.pk, payload={"journal": journal.pk, "wallet": wallet.pk, "amount": amount})
    return journal


def transfer(
    source: Wallet,
    destination: Wallet,
    amount: int,
    *,
    memo: str = "",
    fraud: FraudEngine | None = None,
    now: datetime | None = None,
) -> Journal:
    """Move money between two wallets: fraud rules first, the database as the final guard against overdrafts."""
    require_positive(amount)
    if source.pk == destination.pk:
        raise SameWallet("A wallet cannot send money to itself.")
    attempt = TransferAttempt(source, destination, amount, now or timezone.now())
    if rule := (fraud or default_engine()).check(attempt):
        raise TransferBlocked(rule)
    try:
        with transaction.atomic():
            journal = post_journal("transfer", [(source, -amount), (destination, amount)], memo=memo)
            record_event(
                "transfer.completed",
                key=source.pk,
                payload={"journal": journal.pk, "from_wallet": source.pk, "to_wallet": destination.pk, "amount": amount},
            )
    except IntegrityError as exc:
        raise InsufficientFunds(f"{source.name} does not have {amount} paise to send.") from exc
    return journal


def record_captured_payment(wallet: Wallet, amount: int, payment_id: str) -> Journal | None:
    """
    The provider says a card payment for this wallet succeeded: credit it, once.

    The payment id becomes the journal's unique reference, so a second delivery of
    the same webhook finds it and returns None ("already done") instead of paying twice.
    """
    if Journal.objects.filter(reference=payment_id).exists():
        return None
    try:
        return top_up(wallet, amount, reference=payment_id)
    except IntegrityError:  # the same webhook, delivered twice at the same moment
        return None
