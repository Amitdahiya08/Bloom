"""Stage 6: Signed webhooks and reconciliation."""
import hashlib
import hmac
import io
import json
import time

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError

from bloom_test import BloomTestCase


def signature(body: bytes, timestamp: int, secret: str) -> str:
    return hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()


class Part1WebhookTests(BloomTestCase):
    def setUp(self):
        self.attr("pay.redis_client", "get_redis")().flushall()
        self.Wallet = self.model("pay", "Wallet")
        self.Journal = self.model("pay", "Journal")
        self.Entry = self.model("pay", "Entry")
        self.mina = self.Wallet.objects.create(name="Mina")
        self.secret = getattr(settings, "PAY_WEBHOOK_SECRET", None)
        if not self.secret:
            self.fail("Add PAY_WEBHOOK_SECRET to studio/settings.py (read from the environment, with a local default).")

    def deliver(self, event, timestamp=None, secret=None, tamper=False):
        body = json.dumps(event).encode()
        timestamp = int(time.time()) if timestamp is None else timestamp
        sig = signature(body, timestamp, secret or self.secret)
        if tamper:
            body = body.replace(b"50000", b"99999")
        headers = {"X-Petal-Timestamp": str(timestamp), "X-Petal-Signature": sig}
        return self.client.post(self.url("pay:provider-webhook"), body, content_type="application/json", headers=headers)

    def captured(self, payment_id="pay_001", amount=50000):
        return {"id": f"evt_{payment_id}", "type": "payment.captured",
                "data": {"wallet": self.mina.id, "amount": amount, "payment_id": payment_id}}

    def balance(self):
        return self.Wallet.objects.get(pk=self.mina.pk).balance

    def test_01_verify(self):
        """webhooks.verify accepts a correct signature and rejects a changed body or an old timestamp"""
        verify = self.attr("pay.webhooks", "verify")
        Rejected = self.attr("pay.webhooks", "WebhookRejected")
        body, now = b'{"hello": "petal"}', 1_900_000_000
        good = signature(body, now, "s3cret")
        verify(body, timestamp=str(now), signature=good, secret="s3cret", now=now + 10)
        with self.assertRaises(Rejected, msg="verify() must reject a body that changed after signing."):
            verify(b'{"hello": "thief"}', timestamp=str(now), signature=good, secret="s3cret", now=now)
        with self.assertRaises(Rejected, msg="verify() must reject a timestamp more than 5 minutes old (a replay)."):
            verify(body, timestamp=str(now), signature=good, secret="s3cret", now=now + 301)

    def test_02_webhook_credits_wallet(self):
        """A correctly signed payment.captured webhook credits the wallet, with the payment id as reference"""
        response = self.deliver(self.captured())
        self.assert_status(response, 200, "a correctly signed webhook")
        self.assertEqual(self.json_body(response).get("status"), "processed", 'Answer {"status": "processed"}.')
        self.assertEqual(self.balance(), 50000, "Mina's wallet should be credited 50000 paise.")
        self.assertTrue(self.Journal.objects.filter(reference="pay_001").exists(), 'The journal\'s reference should be the payment_id "pay_001".')

    def test_03_bad_signature(self):
        """A webhook with a wrong signature or a changed body answers 400 and credits nothing"""
        self.assert_status(self.deliver(self.captured(), secret="not-the-secret"), 400, "a webhook signed with the wrong secret")
        self.assert_status(self.deliver(self.captured(), tamper=True), 400, "a webhook whose body changed after signing")
        self.assertEqual(self.balance(), 0, "A rejected webhook must not move money.")

    def test_04_replayed_old_webhook(self):
        """A correctly signed webhook from an hour ago answers 400 (replay protection)"""
        self.assert_status(self.deliver(self.captured(), timestamp=int(time.time()) - 3600), 400, "a webhook signed an hour ago")
        self.assertEqual(self.balance(), 0, "A replayed webhook must not move money.")

    def test_05_delivered_twice(self):
        """The same payment delivered twice credits the wallet once"""
        self.assert_status(self.deliver(self.captured()), 200, "the first delivery")
        again = self.deliver(self.captured())
        self.assert_status(again, 200, "the second delivery (providers retry; answer 200 so they stop)")
        self.assertEqual(self.json_body(again).get("status"), "duplicate", 'The second delivery answers {"status": "duplicate"}.')
        self.assertEqual(self.balance(), 50000, "A payment delivered twice must be credited once.")



class Part2ReconciliationTests(BloomTestCase):
    def setUp(self):
        self.Wallet = self.model("pay", "Wallet")
        self.Journal = self.model("pay", "Journal")
        self.Entry = self.model("pay", "Entry")
        self.mina = self.Wallet.objects.create(name="Mina")

    def test_06_reconcile_finds_drift(self):
        """reconcile() passes a healthy ledger and reports a wallet whose cached balance drifted"""
        reconcile = self.attr("pay.reconciliation", "reconcile")
        self.attr("pay.services", "top_up")(self.mina, 70000)
        self.assertTrue(reconcile().ok, "A ledger written only through post_journal should reconcile (report.ok is True).")
        self.Wallet.objects.filter(pk=self.mina.pk).update(balance=99999)
        report = reconcile()
        self.assertFalse(report.ok, "After the cached balance was changed behind the ledger's back, report.ok should be False.")
        drifted = [d.get("wallet") for d in report.drifted_wallets]
        self.assertIn(self.mina.pk, drifted, 'report.drifted_wallets should list Mina, like {"wallet": id, "cached": ..., "from_entries": ...}.')

    def test_07_reconcile_finds_unbalanced_journal(self):
        """A journal whose entries do not add up to 0 is reported, and the command fails loudly"""
        reconcile = self.attr("pay.reconciliation", "reconcile")
        self.attr("pay.services", "top_up")(self.mina, 70000)
        out = io.StringIO()
        call_command("reconcile_ledger", stdout=out)
        self.assertIn("balanced", out.getvalue().lower(), 'On a healthy ledger the command prints that the ledger is "balanced".')
        stray = self.Journal.objects.create(kind="stray")
        self.Entry.objects.create(journal=stray, wallet=self.mina, amount=123)
        self.assertIn(stray.pk, reconcile().unbalanced_journals, "report.unbalanced_journals should list the stray journal's id.")
        with self.assertRaises((CommandError, SystemExit), msg="reconcile_ledger should raise CommandError when the ledger does not balance."):
            call_command("reconcile_ledger", stdout=io.StringIO())
