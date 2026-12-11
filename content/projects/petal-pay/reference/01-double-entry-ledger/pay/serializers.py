"""How Petal Pay objects become JSON, and how incoming JSON is checked."""
from rest_framework import serializers

from pay.ledger import balance_of
from pay.models import Entry, Journal, Wallet


class WalletSerializer(serializers.ModelSerializer):
    balance = serializers.SerializerMethodField()

    class Meta:
        model = Wallet
        fields = ["id", "name", "kind", "balance", "created_at"]
        read_only_fields = ["kind", "created_at"]

    def get_balance(self, wallet: Wallet) -> int:
        return balance_of(wallet)


class EntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Entry
        fields = ["wallet", "amount"]


class JournalSerializer(serializers.ModelSerializer):
    entries = EntrySerializer(many=True, read_only=True)

    class Meta:
        model = Journal
        fields = ["id", "kind", "memo", "reference", "created_at", "entries"]


class AmountSerializer(serializers.Serializer):
    """An amount in paise: a whole number, at least 1."""

    amount = serializers.IntegerField(min_value=1)
