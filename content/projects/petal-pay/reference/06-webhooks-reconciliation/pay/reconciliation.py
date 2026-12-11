"""
Reconciliation: prove the ledger is right, instead of hoping.

Three facts must always hold:
  1. every journal's entries add up to 0 (no money created or destroyed),
  2. therefore all entries together add up to 0,
  3. every wallet's cached balance equals the sum of its entries (no drift).
This module checks them and reports. It never "fixes" money by itself: a human
looks at every break.
"""
from dataclasses import dataclass, field

from django.db.models import Sum

from pay.models import Entry, Journal, Wallet


@dataclass
class Report:
    journals_checked: int
    wallets_checked: int
    ledger_total: int
    unbalanced_journals: list[int] = field(default_factory=list)
    drifted_wallets: list[dict] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.ledger_total == 0 and not self.unbalanced_journals and not self.drifted_wallets


def unbalanced_journals() -> list[int]:
    totals = Journal.objects.annotate(total=Sum("entries__amount")).order_by("id")
    return [journal.pk for journal in totals if (journal.total or 0) != 0]


def drifted_wallets() -> list[dict]:
    wallets = Wallet.objects.annotate(from_entries=Sum("entries__amount")).order_by("id")
    return [
        {"wallet": w.pk, "name": w.name, "cached": w.balance, "from_entries": w.from_entries or 0}
        for w in wallets
        if w.balance != (w.from_entries or 0)
    ]


def reconcile() -> Report:
    return Report(
        journals_checked=Journal.objects.count(),
        wallets_checked=Wallet.objects.count(),
        ledger_total=Entry.objects.aggregate(total=Sum("amount"))["total"] or 0,
        unbalanced_journals=unbalanced_journals(),
        drifted_wallets=drifted_wallets(),
    )
