"""
The ledger's core: the only place that writes Journals and Entries.

Every money movement in Petal Pay goes through post_journal(). Because there is
exactly one write path, the golden rule (entries add up to zero) is checked in
exactly one place.
"""
from django.db import transaction
from django.db.models import Sum

from pay.models import Entry, Journal, Wallet

Line = tuple[Wallet, int]


class UnbalancedJournal(Exception):
    """The lines of a journal do not add up to zero, so it would create or destroy money."""


def check_balanced(lines: list[Line]) -> None:
    if len(lines) < 2:
        raise UnbalancedJournal("A journal needs at least two lines: money leaves one place and arrives in another.")
    if any(amount == 0 for _, amount in lines):
        raise UnbalancedJournal("Every line must move some money (no zero amounts).")
    total = sum(amount for _, amount in lines)
    if total != 0:
        raise UnbalancedJournal(f"The lines add up to {total} paise, not 0.")


@transaction.atomic
def post_journal(kind: str, lines: list[Line], *, memo: str = "", reference: str | None = None) -> Journal:
    """Write one balanced journal and its entries, all or nothing."""
    check_balanced(lines)
    journal = Journal.objects.create(kind=kind, memo=memo, reference=reference)
    Entry.objects.bulk_create(Entry(journal=journal, wallet=wallet, amount=amount) for wallet, amount in lines)
    return journal


def balance_of(wallet: Wallet) -> int:
    """A wallet's balance is not stored anywhere: it is the sum of its entries."""
    return wallet.entries.aggregate(total=Sum("amount"))["total"] or 0
