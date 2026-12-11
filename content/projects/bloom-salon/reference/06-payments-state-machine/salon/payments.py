"""
Talking to the payment provider.

The rest of the salon depends on the PaymentGateway interface, never on a real
provider (Dependency Inversion). FakeGateway stands in for Razorpay or Stripe
while you learn; swapping in a real one changes only get_gateway().
"""
from typing import Protocol


class PaymentDeclined(Exception):
    """The provider answered: no (for example, the card was declined)."""


class GatewayTimeout(Exception):
    """The provider did not answer in time. The charge may or may not have happened."""


class PaymentGateway(Protocol):
    def charge(self, *, amount: int, token: str, reference: str) -> str:
        """Charge the card behind token. Return the provider's charge id."""
        ...

    def refund(self, *, charge_id: str, amount: int) -> None:
        """Give the money for one charge back."""
        ...


class FakeGateway:
    """
    A pretend provider, driven by test card tokens (real providers have these too):

        tok_ok        the charge succeeds
        tok_timeout   the provider never answers
        anything else the card is declined
    """

    def charge(self, *, amount: int, token: str, reference: str) -> str:
        if token == "tok_timeout":
            raise GatewayTimeout("The payment provider did not answer.")
        if token != "tok_ok":
            raise PaymentDeclined("The card was declined.")
        return f"ch_fake_{reference}"

    def refund(self, *, charge_id: str, amount: int) -> None:
        return None


def get_gateway() -> PaymentGateway:
    """The one place that decides which provider the salon uses."""
    return FakeGateway()
