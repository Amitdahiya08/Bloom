"""
The shape of Petal Pay's money: Wallet, Journal and Entry.

Money is always an integer number of paise (Rs 1 = 100 paise). Never a float.

Each wallet also keeps a cached balance, updated in the same database
transaction as its entries. The database itself refuses a user wallet below 0.

A Journal is one money event (a top-up, a transfer). Its Entries say which
wallets gained (+) and lost (-) how much. The entries of one journal always add
up to zero: money moves, it is never created or destroyed.
"""
from django.db import models


class Wallet(models.Model):
    class Kind(models.TextChoices):
        USER = "user", "User"
        SYSTEM = "system", "System"

    name = models.CharField(max_length=100)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.USER)
    balance = models.BigIntegerField(default=0, help_text="Paise. A cached copy of the sum of this wallet's entries.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(kind="system") | models.Q(balance__gte=0),
                name="user_wallet_never_negative",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.kind})"


class Journal(models.Model):
    kind = models.CharField(max_length=30)
    memo = models.CharField(max_length=200, blank=True)
    reference = models.CharField(max_length=100, unique=True, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Journal {self.pk} ({self.kind})"


class Entry(models.Model):
    journal = models.ForeignKey(Journal, on_delete=models.PROTECT, related_name="entries")
    wallet = models.ForeignKey(Wallet, on_delete=models.PROTECT, related_name="entries")
    amount = models.BigIntegerField(help_text="Paise. Positive: money in. Negative: money out.")

    class Meta:
        verbose_name_plural = "entries"
        constraints = [
            models.CheckConstraint(condition=~models.Q(amount=0), name="entry_amount_not_zero"),
        ]

    def __str__(self) -> str:
        return f"{self.wallet.name} {self.amount:+d}"
