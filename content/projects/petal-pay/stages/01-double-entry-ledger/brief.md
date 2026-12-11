## What you will build

The heart of Petal Pay: wallets, journals and entries, one function that writes them, and an API to open a wallet and top it up. Amounts are always integers in paise.

| Piece | Contract |
|---|---|
| App | `pay`, switched on in `INSTALLED_APPS`; `studio/urls.py` includes `pay.urls` at `api/pay/`; `app_name = "pay"` |
| `Wallet` | `name` (CharField), `kind` (`"user"` or `"system"`, default `"user"`), `created_at` |
| `Journal` | `kind` (CharField, e.g. `"topup"`), `memo` (CharField, blank), `reference` (CharField, `unique=True, null=True, blank=True`), `created_at` |
| `Entry` | `journal` (FK, `related_name="entries"`), `wallet` (FK, `related_name="entries"`), `amount` (`BigIntegerField`, paise, + in / − out). A `CheckConstraint`: amount is never 0 |
| `pay/ledger.py` | `post_journal(kind, lines, *, memo="", reference=None) -> Journal`, where `lines` is a list of `(wallet, amount)`. Raises `UnbalancedJournal` (fewer than 2 lines, a zero line, or a sum that is not 0) and saves nothing. `balance_of(wallet) -> int` sums the wallet's entries |
| `pay/services.py` | `top_up(wallet, amount, *, reference=None) -> Journal`: moves `amount` from a system wallet named `"bank"` (created on first use) into `wallet` |
| `POST /api/pay/wallets/` | `{"name": "Mina"}` → `201` `{"id", "name", "kind", "balance", "created_at"}`, balance `0`. URL names `pay:wallet-list`, `pay:wallet-detail` |
| `GET /api/pay/wallets/<id>/` | `200`, the same shape with the current balance |
| `POST /api/pay/wallets/<id>/topup/` | `{"amount": 50000}` → `201` with the journal: `{"id", "kind", "memo", "reference", "created_at", "entries": [{"wallet", "amount"}]}`. Amounts that are not whole numbers of at least 1 → `400`. URL name `pay:wallet-topup` |

Never update or delete entries or journals in this project. Wallets are not editable through the API.

## Steps

1. **Switch it on.** Bloom copied a `pay` app into your studio. Add `"pay",` to `INSTALLED_APPS` and `path("api/pay/", include("pay.urls")),` to `studio/urls.py`.

2. **The three models.** In `pay/models.py`, write `Wallet`, `Journal` and `Entry` from the table. Use `models.TextChoices` for `kind`. Add the constraint to `Entry.Meta`: `models.CheckConstraint(condition=~models.Q(amount=0), name="entry_amount_not_zero")`. Make and apply the migration:
   ```sh
   uv run python manage.py makemigrations pay
   uv run python manage.py migrate
   ```
   Run your checks: the first two go green. ✿

3. **The one door.** Create `pay/ledger.py` with `UnbalancedJournal`, `post_journal` and `balance_of`. Check the lines *before* creating anything, then create the journal and its entries inside `@transaction.atomic`, so a crash halfway saves nothing.

4. **Top-ups.** Create `pay/services.py`. A helper `system_wallet(name)` can `get_or_create` a wallet with `kind="system"`. `top_up` posts `[(bank, -amount), (wallet, amount)]` with kind `"topup"`.

5. **Serializers.** In `pay/serializers.py`: a `WalletSerializer` whose `balance` comes from `balance_of` (a `SerializerMethodField`), a `JournalSerializer` with nested `entries`, and a small `AmountSerializer` with `amount = serializers.IntegerField(min_value=1)`.

6. **The API.** In `pay/views.py`, a `WalletViewSet` with create, retrieve and list (the mixins plus `GenericViewSet`, so no update or delete), limited to `kind="user"` wallets, with `permission_classes = [AllowAny]`. Add a `topup` action (`@action(detail=True, methods=["post"])`) that validates the amount, calls `services.top_up` and answers 201 with the journal. Register the viewset on a `DefaultRouter` in `pay/urls.py` with `basename="wallet"`.

7. **Fill it.** Run `uv run python manage.py seed_pay` (Bloom gave you this command) and open http://127.0.0.1:8000/api/pay/wallets/. Run your checks.

## Done when

- Wallet, Journal and Entry exist with the fields above, and a new wallet is a `"user"` wallet.
- The database refuses an entry of 0 paise.
- `post_journal` refuses lines that do not add up to zero and saves nothing.
- `balance_of` returns the sum of a wallet's entries (0 when it has none).
- `POST /api/pay/wallets/` opens a wallet with balance 0.
- A top-up writes one journal: −amount for the `bank` system wallet, +amount for the wallet.
- Top-ups of 0, negative, fractional or non-numeric amounts answer 400.

## Try it

Open http://127.0.0.1:8000/api/pay/wallets/ and create a wallet with the browsable form. Then open `/api/pay/wallets/<id>/topup/` and POST `{"amount": 50000}`. Look at the journal it returns: two entries that add up to zero. Open the wallet again: ₹500.00, stored as `50000`.

In the admin (http://127.0.0.1:8000/admin/), open the `bank` wallet's journals. Then in the shell, prove the golden rule:

```sh
uv run python manage.py shell -c "from django.db.models import Sum; from pay.models import Entry; print(Entry.objects.aggregate(Sum('amount')))"
```

The whole ledger adds up to `0`.

## If you get stuck

- **`no such table: pay_wallet`**: run `makemigrations pay` and then `migrate`.
- **The top-up answers 404**: the viewset's queryset only has user wallets, and you used a system wallet's id, or the router `basename` is not `"wallet"`.
- **`balance_of` returns `None`**: `Sum` of no rows is `None`. Write `... ["total"] or 0`.
- **A bad amount answers 500 instead of 400**: validate with `AmountSerializer(data=request.data)` and `is_valid(raise_exception=True)` before calling the service.
