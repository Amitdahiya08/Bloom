---
title: The double-entry ledger
summary: Money is never created or destroyed, only moved. Store every movement as entries that add up to zero, in integer paise, and the books can always be checked.
minutes: 8
---

## Why this matters

Mina tops up ₹500 and sends ₹200 to Tara. Where did the ₹500 come from? Where did the ₹200 go? A wallet that stores only "Mina: 300" cannot answer, and the day a balance looks wrong nobody can say why. Every serious payments company keeps a **ledger** instead: a permanent record of every movement, from which every balance can be rebuilt. This is the first thing a fintech interviewer checks you understand.

## The idea

**Money as integers.** Computers store floats in binary, and most decimal fractions have no exact binary form:

```python
>>> 0.1 + 0.2
0.30000000000000004
>>> 0.1 + 0.2 == 0.3
False
```

A rounding error of a fraction of a paisa, repeated across millions of payments, is real money. So money is stored as a whole number of the smallest unit: **paise** (₹1 = 100 paise). ₹499.50 is `49950`. You format it as rupees only when you show it to a person.

**Double-entry.** Accountants solved "where did it come from?" more than five hundred years ago. Every movement is written as at least two **entries**: one account loses money (a negative amount), another gains it (a positive amount), and the entries of one movement **always add up to zero**. Money is moved, never created or destroyed. That rule makes mistakes visible: if the entries do not sum to zero, something is wrong, and you know exactly which movement.

In Petal Pay:

| Word | Meaning |
|---|---|
| **Wallet** | an account that holds money (Mina's wallet, or a system wallet) |
| **Journal** | one money event, like "top-up" or "transfer" |
| **Entry** | one line of a journal: which wallet, how many paise, + or − |

A top-up of ₹500 is one journal with two entries:

```mermaid
flowchart LR
    J["Journal 1: top-up"] --> E1["Entry: bank −50000"]
    J --> E2["Entry: Mina +50000"]
    E1 --> S["Sum = 0"]
    E2 --> S
```

But the ₹500 came from outside Petal Pay, from Mina's bank card. To keep the zero-sum rule, the outside world is a wallet too: a **system wallet** called `bank`. Its balance goes negative (−50000), and that is correct: it mirrors exactly the real money that users now hold inside Petal Pay. Add up every wallet in the system and you always get 0.

**Balances are derived.** A wallet's balance is not a number you edit. It is the sum of its entries. If anyone asks "why is Mina at ₹300?", you list her entries. The ledger is **append-only**: you never update or delete an entry. A mistake is fixed with a new journal that reverses it, so history stays honest.

**Where the rules live.** Some rules fit in the database: "an entry is never 0 paise" is a `CheckConstraint` on one row, so the database refuses a bad row from any code path. "The entries of a journal add up to 0" spans several rows, which a check constraint cannot see. So you give the ledger **one write path**, a single function that every top-up and transfer must use, and it checks the sum before saving anything. (In the last stage, a reconciliation job proves the rule held.)

## See it in code

A class trip fund (not your wallet) as a ledger in plain Python, amounts in paise:

```python
entries = []  # (event, account, paise)

def post(event: str, lines: list[tuple[str, int]]) -> None:
    if sum(amount for _, amount in lines) != 0:
        raise ValueError("unbalanced: money would appear or vanish")
    entries.extend((event, account, amount) for account, amount in lines)

def balance(account: str) -> int:
    return sum(amount for _, acc, amount in entries if acc == account)

post("trip-fund collected", [("cash", -60000), ("trip-fund", 60000)])
post("bus booked", [("trip-fund", -45000), ("bus-company", 45000)])
```

```text
>>> balance("trip-fund"), balance("bus-company"), balance("cash")
(15000, 45000, -60000)
>>> sum(amount for *_, amount in entries)
0
>>> post("oops", [("trip-fund", -100), ("snacks", 90)])
ValueError: unbalanced: money would appear or vanish
```

In Django the same balance is one query: `wallet.entries.aggregate(total=Sum("amount"))["total"]`. `Sum` over no rows gives `None`, so add `or 0`. Use `BigIntegerField` for paise: a plain `IntegerField` tops out around ₹2.1 crore, and a busy system wallet passes that quickly.

## Clean code corner

**One door in.** If top-ups, transfers and refunds each create `Entry` rows themselves, the zero-sum rule lives in three places, and the fourth feature forgets it. Put every write behind one function.

```python
# Before: every feature writes entries its own way
Entry.objects.create(journal=j, wallet=bank, amount=-amount)
Entry.objects.create(journal=j, wallet=mina, amount=amount)

# After: one write path checks the rule, every feature calls it
post_journal("topup", [(bank, -amount), (mina, amount)])
```

> [!CLEAN]
> When a rule must never be broken, give the data one door and check the rule at that door.

## Interview corner

> [!INTERVIEW]
> "I store money as integer minor units in a double-entry ledger: every movement is a journal whose entries sum to zero, balances are derived from the entries, and the ledger is append-only, so every balance can be explained and rebuilt."

- Why not store money as a float? What would you use instead?
- What is double-entry bookkeeping, and what does it buy an engineering team?
- A balance looks wrong. How does a ledger help you find out why?

## Remember

- Money is an integer in the smallest unit (paise). Never a float.
- A journal is one money event; its entries add up to zero. Money moves, it is never created.
- The outside world is a system wallet (`bank`); its negative balance mirrors what users hold.
- A balance is the sum of entries. Entries are never edited or deleted.
- Row rules go in database constraints; the zero-sum rule goes in the one function every write must use.
