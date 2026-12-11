"""
Signed webhooks: how we know a webhook really came from the payment provider.

The provider and Petal Pay share a secret. The provider sends
    X-Petal-Timestamp: 1767225600
    X-Petal-Signature: hex(HMAC-SHA256(secret, "<timestamp>.<raw body>"))
We compute the same HMAC and compare. Only someone with the secret can produce
it, and signing the timestamp too means an old message cannot be replayed later.
"""
import hashlib
import hmac

TOLERANCE_SECONDS = 5 * 60


class WebhookRejected(Exception):
    """The webhook is not provably from the provider, or it is too old."""


def sign(payload: bytes, timestamp: int, secret: str) -> str:
    message = f"{timestamp}.".encode() + payload
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def verify(payload: bytes, *, timestamp: str, signature: str, secret: str, now: int) -> None:
    """Return quietly if the webhook is genuine and fresh; raise WebhookRejected if not."""
    try:
        sent_at = int(timestamp)
    except ValueError:
        raise WebhookRejected("Missing or unreadable X-Petal-Timestamp.") from None
    if abs(now - sent_at) > TOLERANCE_SECONDS:
        raise WebhookRejected("This webhook is too old (or from the future). Possible replay.")
    if not hmac.compare_digest(sign(payload, sent_at, secret), signature):
        raise WebhookRejected("The signature does not match.")
