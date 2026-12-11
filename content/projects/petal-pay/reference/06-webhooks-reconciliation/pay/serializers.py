"""How Petal Pay objects become JSON, and how incoming JSON is checked."""
from rest_framework import serializers

from pay.models import Entry, Journal, Wallet


class WalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wallet
        fields = ["id", "name", "kind", "balance", "created_at"]
        read_only_fields = ["kind", "balance", "created_at"]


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


class TransferRequestSerializer(serializers.Serializer):
    """Checks the JSON sent to POST /api/pay/transfers/."""

    from_wallet = serializers.PrimaryKeyRelatedField(queryset=Wallet.objects.filter(kind=Wallet.Kind.USER))
    to_wallet = serializers.PrimaryKeyRelatedField(queryset=Wallet.objects.filter(kind=Wallet.Kind.USER))
    amount = serializers.IntegerField(min_value=1)
    memo = serializers.CharField(max_length=200, required=False, default="")


class CapturedPaymentSerializer(serializers.Serializer):
    """The "data" of a payment.captured webhook."""

    wallet = serializers.PrimaryKeyRelatedField(queryset=Wallet.objects.filter(kind=Wallet.Kind.USER))
    amount = serializers.IntegerField(min_value=1)
    payment_id = serializers.CharField(max_length=100)
