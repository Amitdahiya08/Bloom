## What you will build

Wallets get a fast cached balance, protected by the database, and money can move between users. A transfer is a journal of kind `"transfer"`, written through your one door, `post_journal`.

| Piece | Contract |
|---|---|
| `Wallet.balance` | `BigIntegerField(default=0)`, paise. Updated by `post_journal` in the same transaction as the entries |
| Constraint | `CheckConstraint` on `Wallet`: `kind` is `"system"` **or** `balance >= 0` (name it e.g. `user_wallet_never_negative`) |
| `services.transfer(source, destination, amount, *, memo="") -> Journal` | posts `[(source, -amount), (destination, amount)]`. Raises `InsufficientFunds` when the source is short, `SameWallet` when source is destination, `InvalidAmount` for amounts below 1 |
| `POST /api/pay/transfers/` | `{"from_wallet": id, "to_wallet": id, "amount": paise, "memo": "optional"}` → `201` with the journal JSON (as in stage 1, `kind: "transfer"`). URL name `pay:transfer-list` |
| | not enough money → `409` `{"error": "..."}`, nothing saved. Same wallet, unknown wallet, or amount below 1 → `400` |
| Wallet JSON | `balance` now comes from the `balance` column |

## Steps

1. **The column and the guard.** Add `balance` and the constraint to `Wallet` (`models.Q(kind="system") | models.Q(balance__gte=0)`), then make and apply the migration. Run your checks: the constraint check goes green.

2. **Keep it in step.** In `post_journal`, after creating the entries, update each line's wallet with `Wallet.objects.filter(pk=wallet.pk).update(balance=F("balance") + amount)`, looping over the lines sorted by wallet id. It is already inside `@transaction.atomic`, so a refused update rolls everything back.

3. **Show it.** In `WalletSerializer`, drop the method field and list `balance` as a normal (read-only) field. Your stage 1 checks still pass: the cached number equals the sum.

4. **Transfer.** In `pay/services.py`, add `InsufficientFunds`, `SameWallet` and `transfer`. Validate the amount and the wallets, then call `post_journal` inside `try` and turn `IntegrityError` into `InsufficientFunds` (`raise ... from exc`).

5. **The endpoint.** Add a `TransferRequestSerializer` (two `PrimaryKeyRelatedField`s limited to user wallets, an `IntegerField(min_value=1)`, an optional `memo`). Add a `TransferViewSet` with `create` (and retrieve, to look at a transfer later), and register it with `basename="transfer"`. Map `SameWallet` to 400 and `InsufficientFunds` to 409, with an `error(message, code)` helper so every error has the same shape.

6. **Overdraw on purpose.** Try sending more than a wallet holds (see Try it): 409, and nothing changed. ✿ Run your checks.

## Done when

- The database refuses a user wallet with a negative balance; system wallets may go below 0.
- `Wallet.balance` follows every top-up and transfer.
- `POST /api/pay/transfers/` moves money in one balanced journal and answers 201.
- Sending more than the balance answers 409 and changes nothing; sending the whole balance leaves exactly 0.
- Sending to yourself or sending 0 answers 400.
- `services.transfer` raises `InsufficientFunds` when the sender is short.

## Try it

Run `uv run python manage.py seed_pay` if you have not, then open http://127.0.0.1:8000/api/pay/transfers/ and POST:

```json
{"from_wallet": 1, "to_wallet": 3, "amount": 20000, "memo": "boba"}
```

Open both wallets: ₹200 moved. Now send `9999999` from the same wallet: `409`, and the balances did not move. In the admin, open the latest journals: the refused transfer left nothing behind.

## If you get stuck

- **`makemigrations` asks for a default**: give `balance` a `default=0` in the model.
- **The overdraft answers 500**: the `IntegrityError` is not caught. Catch it around `post_journal` in `transfer` and raise `InsufficientFunds`.
- **The overdraft answers 409 but the receiver still got the money**: the balance updates ran outside the atomic block. Keep them inside `post_journal`, which is `@transaction.atomic`.
- **Top-ups fail with IntegrityError**: the constraint forgot system wallets. The `bank` wallet must be allowed below 0: `Q(kind="system") | Q(balance__gte=0)`.
