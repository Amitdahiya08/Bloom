"""
Fraud rules, one class per rule (the Strategy pattern).

Every rule answers one question, "does this transfer break me?". The engine asks
each rule in turn. A new rule is a new class added to the list: the engine and
the transfer code never change (Open/Closed).
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

from pay.models import Wallet


@dataclass(frozen=True)
class TransferAttempt:
    source: Wallet
    destination: Wallet
    amount: int  # paise
    now: datetime


class FraudRule(Protocol):
    code: str

    def violated(self, attempt: TransferAttempt) -> bool: ...


class MaxAmountRule:
    """No single transfer above a limit (default Rs 50,000)."""

    code = "max_amount"

    def __init__(self, limit: int = 5_000_000) -> None:
        self.limit = limit

    def violated(self, attempt: TransferAttempt) -> bool:
        return attempt.amount > self.limit


class NewWalletRule:
    """A wallet younger than a day may send at most Rs 5,000 at a time."""

    code = "new_wallet_limit"

    def __init__(self, limit: int = 500_000, min_age: timedelta = timedelta(days=1)) -> None:
        self.limit = limit
        self.min_age = min_age

    def violated(self, attempt: TransferAttempt) -> bool:
        is_new = attempt.now - attempt.source.created_at < self.min_age
        return is_new and attempt.amount > self.limit


class FraudEngine:
    def __init__(self, rules: list[FraudRule]) -> None:
        self.rules = rules

    def check(self, attempt: TransferAttempt) -> str | None:
        """The code of the first rule the attempt breaks, or None when it is clean."""
        for rule in self.rules:
            if rule.violated(attempt):
                return rule.code
        return None


def default_engine() -> FraudEngine:
    return FraudEngine([MaxAmountRule(), NewWalletRule()])
