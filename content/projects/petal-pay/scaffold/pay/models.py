"""
The shape of Petal Pay's money: Wallet, Journal and Entry (and later the outbox).

Money is always an integer number of paise (Rs 1 = 100 paise). Never a float.
"""
from django.db import models  # noqa: F401
