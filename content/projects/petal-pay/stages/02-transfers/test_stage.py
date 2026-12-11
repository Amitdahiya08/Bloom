"""Stage 2: Transfers that never overdraw."""
from django.db import IntegrityError, transaction

from bloom_test import BloomTestCase


def reset_redis() -> None:
    """Later stages keep counters in Redis; start every check from an empty one."""
    try:
        from pay.redis_client import get_redis
    except ImportError:
        return
    get_redis().flushall()


class TransferTests(BloomTestCase):
    def setUp(self):
        reset_redis()
        self.Wallet = self.model("pay", "Wallet")
        self.Journal = self.model("pay", "Journal")
        self.require_fields(self.Wallet, "balance")
        top_up = self.attr("pay.services", "top_up")
        self.mina = self.Wallet.objects.create(name="Mina")
        self.tara = self.Wallet.objects.create(name="Tara")
        top_up(self.mina, 100_000)

    def send(self, amount, source=None, destination=None):
        body = {"from_wallet": (source or self.mina).id, "to_wallet": (destination or self.tara).id, "amount": amount}
        return self.client.post(self.url("pay:transfer-list"), body, content_type="application/json")

    def balances(self):
        return [self.Wallet.objects.get(pk=w.pk).balance for w in (self.mina, self.tara)]

    def test_01_never_negative(self):
        """The database refuses a user wallet with a negative balance"""
        try:
            with transaction.atomic():
                self.Wallet.objects.filter(pk=self.tara.pk).update(balance=-1)
        except IntegrityError:
            return
        self.fail("A user wallet was saved with balance -1. Add the CheckConstraint from the brief to Wallet, then makemigrations.")

    def test_02_cached_balance(self):
        """Wallet.balance follows the entries: a top-up raises it, and system wallets may go below 0"""
        self.assertEqual(self.balances(), [100_000, 0], "After a 100000 paise top-up, Mina's Wallet.balance should be 100000. "
                         "Does post_journal update the balances?")
        bank = self.Wallet.objects.get(name="bank", kind="system")
        self.assertEqual(bank.balance, -100_000, "The bank system wallet should be at -100000 after the top-up.")

    def test_03_transfer(self):
        """POST /api/pay/transfers/ moves money in one balanced journal"""
        response = self.send(30_000)
        self.assert_status(response, 201, "a transfer Mina can afford")
        body = self.json_body(response)
        self.assertEqual(body.get("kind"), "transfer", 'The transfer answers with its journal, kind "transfer".')
        self.assertEqual(sorted(e["amount"] for e in body.get("entries", [])), [-30_000, 30_000],
                         "The journal should have two entries: -30000 for Mina and +30000 for Tara.")
        self.assertEqual(self.balances(), [70_000, 30_000], "After sending 30000, Mina has 70000 and Tara 30000.")

    def test_04_overdraft(self):
        """Sending more than you have answers 409 and changes nothing"""
        journals = self.Journal.objects.count()
        response = self.send(100_001)
        self.assert_status(response, 409, "a transfer bigger than Mina's balance")
        self.assertIn("error", self.json_body(response), 'A 409 needs a JSON body like {"error": "..."}.')
        self.assertEqual(self.balances(), [100_000, 0], "A refused transfer must not change any balance.")
        self.assertEqual(self.Journal.objects.count(), journals, "A refused transfer must not leave a journal behind.")

    def test_05_whole_balance(self):
        """Sending exactly your whole balance works, and leaves 0"""
        self.assert_status(self.send(100_000), 201, "sending exactly Mina's whole balance")
        self.assertEqual(self.balances(), [0, 100_000], "Mina should be at exactly 0.")

    def test_06_bad_requests(self):
        """Sending to yourself, or 0 paise, answers 400"""
        self.assert_status(self.send(500, destination=self.mina), 400, "a transfer from Mina to Mina")
        self.assert_status(self.send(0), 400, "a transfer of 0 paise")
        self.assertEqual(self.balances(), [100_000, 0], "Refused transfers must not change balances.")

    def test_07_service(self):
        """services.transfer raises InsufficientFunds when the sender is short"""
        transfer = self.attr("pay.services", "transfer")
        InsufficientFunds = self.attr("pay.services", "InsufficientFunds")
        with self.assertRaises(InsufficientFunds, msg="transfer() should raise InsufficientFunds when Tara (balance 0) sends 1 paise."):
            transfer(self.tara, self.mina, 1)
