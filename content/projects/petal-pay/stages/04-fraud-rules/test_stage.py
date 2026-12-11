"""Stage 4: Fraud rules as strategies."""
from datetime import datetime, timedelta, timezone

from bloom_test import BloomTestCase

NOW = datetime(2031, 3, 14, 12, 0, tzinfo=timezone.utc)


class FraudTests(BloomTestCase):
    def setUp(self):
        self.attr("pay.redis_client", "get_redis")().flushall()
        self.Wallet = self.model("pay", "Wallet")
        self.Journal = self.model("pay", "Journal")
        top_up = self.attr("pay.services", "top_up")
        self.mina = self.Wallet.objects.create(name="Mina")
        self.tara = self.Wallet.objects.create(name="Tara")
        top_up(self.mina, 10_000_000)

    def attempt(self, amount, wallet_age=timedelta(days=30)):
        TransferAttempt = self.attr("pay.fraud", "TransferAttempt")
        self.mina.created_at = NOW - wallet_age
        return TransferAttempt(source=self.mina, destination=self.tara, amount=amount, now=NOW)

    def make_old(self, wallet):
        self.Wallet.objects.filter(pk=wallet.pk).update(created_at=wallet.created_at - timedelta(days=3))

    def send(self, amount):
        body = {"from_wallet": self.mina.id, "to_wallet": self.tara.id, "amount": amount}
        return self.client.post(self.url("pay:transfer-list"), body, content_type="application/json")

    def test_01_max_amount_rule(self):
        """MaxAmountRule flags transfers above Rs 50,000 and nothing at or below it"""
        rule = self.attr("pay.fraud", "MaxAmountRule")()
        self.assertEqual(rule.code, "max_amount", 'MaxAmountRule.code should be "max_amount".')
        self.assertTrue(rule.violated(self.attempt(5_000_001)), "5000001 paise is above Rs 50,000: the rule is violated.")
        self.assertFalse(rule.violated(self.attempt(5_000_000)), "Exactly Rs 50,000 (5000000 paise) is allowed.")

    def test_02_new_wallet_rule(self):
        """NewWalletRule limits wallets younger than a day to Rs 5,000 per transfer"""
        rule = self.attr("pay.fraud", "NewWalletRule")()
        self.assertEqual(rule.code, "new_wallet_limit", 'NewWalletRule.code should be "new_wallet_limit".')
        self.assertTrue(rule.violated(self.attempt(500_001, wallet_age=timedelta(hours=2))),
                        "A 2-hour-old wallet sending more than Rs 5,000 breaks the rule. Compare attempt.now - source.created_at.")
        self.assertFalse(rule.violated(self.attempt(500_000, wallet_age=timedelta(hours=2))),
                         "A new wallet may send exactly Rs 5,000.")
        self.assertFalse(rule.violated(self.attempt(500_001, wallet_age=timedelta(days=2))),
                         "A 2-day-old wallet is not new: the rule does not apply.")

    def test_03_engine_takes_any_rule(self):
        """FraudEngine runs any rule you give it and returns the first broken rule's code"""
        FraudEngine = self.attr("pay.fraud", "FraudEngine")

        class NoOddAmounts:
            code = "no_odd_amounts"

            def violated(self, attempt):
                return attempt.amount % 2 == 1

        engine = FraudEngine([NoOddAmounts()])
        self.assertEqual(engine.check(self.attempt(101)), "no_odd_amounts", "check() should return the code of the rule that is violated.")
        self.assertIsNone(engine.check(self.attempt(100)), "check() should return None when no rule is violated.")

    def test_04_transfer_uses_the_engine(self):
        """services.transfer(..., fraud=engine) raises TransferBlocked and moves nothing"""
        FraudEngine = self.attr("pay.fraud", "FraudEngine")
        transfer = self.attr("pay.services", "transfer")
        TransferBlocked = self.attr("pay.services", "TransferBlocked")

        class BlockEverything:
            code = "block_everything"

            def violated(self, attempt):
                return True

        with self.assertRaises(TransferBlocked, msg="transfer() with an engine that blocks everything should raise TransferBlocked."):
            transfer(self.mina, self.tara, 100, fraud=FraudEngine([BlockEverything()]))
        self.assertEqual(self.Wallet.objects.get(pk=self.tara.pk).balance, 0, "A blocked transfer must not move money.")

    def test_05_new_wallet_blocked_by_api(self):
        """A brand-new wallet sending Rs 6,000 answers 403 with rule new_wallet_limit"""
        response = self.send(600_000)
        self.assert_status(response, 403, "a Rs 6,000 transfer from a wallet opened today")
        self.assertEqual(self.json_body(response).get("rule"), "new_wallet_limit",
                         'A blocked transfer answers {"error": "...", "rule": "new_wallet_limit"}.')
        self.assertFalse(self.Journal.objects.filter(kind="transfer").exists(), "A blocked transfer must not write a journal.")

    def test_06_old_wallet_limits(self):
        """An older wallet may send Rs 6,000, but Rs 60,000 is blocked by max_amount"""
        self.make_old(self.mina)
        self.assert_status(self.send(600_000), 201, "a Rs 6,000 transfer from a 3-day-old wallet")
        response = self.send(6_000_000)
        self.assert_status(response, 403, "a Rs 60,000 transfer")
        self.assertEqual(self.json_body(response).get("rule"), "max_amount", 'The rule should be "max_amount".')
