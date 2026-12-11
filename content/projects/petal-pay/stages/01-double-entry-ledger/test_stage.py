"""Stage 1: The double-entry ledger."""
from django.db import IntegrityError, transaction

from bloom_test import BloomTestCase


def reset_redis() -> None:
    """Later stages keep counters in Redis; start every check from an empty one."""
    try:
        from pay.redis_client import get_redis
    except ImportError:
        return
    get_redis().flushall()


class LedgerTests(BloomTestCase):
    def setUp(self):
        reset_redis()
        self.Wallet = self.model("pay", "Wallet")
        self.Journal = self.model("pay", "Journal")
        self.Entry = self.model("pay", "Entry")

    def wallet(self, name="Mina"):
        return self.Wallet.objects.create(name=name)

    def test_01_models(self):
        """Wallet, Journal and Entry exist with the fields from the brief"""
        self.require_fields(self.Wallet, "name", "kind", "created_at")
        self.require_fields(self.Journal, "kind", "memo", "reference", "created_at")
        self.require_fields(self.Entry, "journal", "wallet", "amount")
        self.assertEqual(self.wallet().kind, "user", 'A new Wallet should have kind "user" by default.')

    def test_02_zero_entry_refused(self):
        """The database refuses an entry of 0 paise"""
        journal = self.Journal.objects.create(kind="test")
        try:
            with transaction.atomic():
                self.Entry.objects.create(journal=journal, wallet=self.wallet(), amount=0)
        except IntegrityError:
            return
        self.fail("An Entry with amount=0 was saved. Add a CheckConstraint to Entry (amount must not be 0), then makemigrations.")

    def test_03_unbalanced_journal_refused(self):
        """post_journal refuses lines that do not add up to zero, and saves nothing"""
        post_journal = self.attr("pay.ledger", "post_journal")
        Unbalanced = self.attr("pay.ledger", "UnbalancedJournal")
        bank = self.Wallet.objects.create(name="bank", kind="system")
        mina = self.wallet("Mina")
        with self.assertRaises(Unbalanced, msg="post_journal with lines -500 and +400 should raise UnbalancedJournal."):
            post_journal("test", [(bank, -500), (mina, 400)])
        self.assertEqual(self.Journal.objects.count(), 0, "An unbalanced journal must not be saved at all.")
        self.assertEqual(self.Entry.objects.count(), 0, "An unbalanced journal must not leave entries behind.")

    def test_04_balance_is_the_sum_of_entries(self):
        """post_journal saves a balanced journal, and balance_of() sums a wallet's entries"""
        post_journal = self.attr("pay.ledger", "post_journal")
        balance_of = self.attr("pay.ledger", "balance_of")
        bank = self.Wallet.objects.create(name="bank", kind="system")
        mina = self.wallet("Mina")
        self.assertEqual(balance_of(mina), 0, "A wallet with no entries has balance 0 (Sum gives None: use `or 0`).")
        journal = post_journal("test", [(bank, -500), (mina, 500)], memo="cash in")
        self.assertEqual(journal.entries.count(), 2, "The journal should have one entry per line (related_name='entries').")
        post_journal("test", [(bank, -200), (mina, 200)])
        self.assertEqual((balance_of(bank), balance_of(mina)), (-700, 700), "balance_of() should add up all of the wallet's entries.")

    def test_05_open_a_wallet(self):
        """POST /api/pay/wallets/ opens a wallet with balance 0"""
        response = self.client.post(self.url("pay:wallet-list"), {"name": "Mina"}, content_type="application/json")
        self.assert_status(response, 201, "POST /api/pay/wallets/")
        body = self.json_body(response)
        for key in ("id", "name", "kind", "balance"):
            self.assertIn(key, body, f'The wallet JSON needs "{key}". It has: {", ".join(body)}.')
        self.assertEqual(body["balance"], 0, "A new wallet's balance is 0.")
        detail = self.client.get(self.url("pay:wallet-detail", body["id"]))
        self.assert_status(detail, 200, "GET /api/pay/wallets/<id>/")

    def test_06_top_up(self):
        """A top-up moves money from the bank system wallet into the wallet, in one balanced journal"""
        mina = self.wallet()
        response = self.client.post(self.url("pay:wallet-topup", mina.id), {"amount": 50000}, content_type="application/json")
        self.assert_status(response, 201, "POST /api/pay/wallets/<id>/topup/")
        entries = self.json_body(response).get("entries", [])
        self.assertEqual(sorted(e["amount"] for e in entries), [-50000, 50000],
                         'The top-up journal JSON should list "entries": one of -50000 (the bank) and one of +50000 (Mina).')
        bank = self.Wallet.objects.filter(name="bank", kind="system").first()
        self.assertIsNotNone(bank, 'Top-ups should take the money from a system wallet named "bank".')
        balance = self.json_body(self.client.get(self.url("pay:wallet-detail", mina.id)))["balance"]
        self.assertEqual(balance, 50000, "After a 50000 paise top-up, the wallet's balance should be 50000.")

    def test_07_bad_amounts(self):
        """Top-ups of 0, negative or fractional amounts answer 400 and move nothing"""
        mina = self.wallet()
        for amount in (0, -100, 12.5, "lots"):
            response = self.client.post(self.url("pay:wallet-topup", mina.id), {"amount": amount}, content_type="application/json")
            self.assert_status(response, 400, f"a top-up of {amount!r}")
        self.assertEqual(self.Journal.objects.count(), 0, "A refused top-up must not write a journal.")
