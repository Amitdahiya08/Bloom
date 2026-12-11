"""
The shape of Bloom Salon's data.

    Service  1 --- * Booking * --- 1 Slot * --- 1 Stylist * --- * Service

Constraints live here, in the database, so bad data is impossible, not just unlikely.
"""
from django.db import models


class Service(models.Model):
    """Something the salon sells, like a haircut."""

    name = models.CharField(max_length=100, unique=True)
    duration_minutes = models.PositiveIntegerField()
    price = models.PositiveIntegerField(help_text="Whole rupees. Money is never a float.")

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(duration_minutes__gt=0),
                name="service_duration_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.duration_minutes} min)"


class Stylist(models.Model):
    """A person who does services. Each stylist offers some of the services."""

    name = models.CharField(max_length=100)
    services = models.ManyToManyField(Service, related_name="stylists", blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Slot(models.Model):
    """One bookable stretch of one stylist's time."""

    stylist = models.ForeignKey(Stylist, on_delete=models.CASCADE, related_name="slots")
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()

    class Meta:
        ordering = ["starts_at"]
        constraints = [
            models.UniqueConstraint(fields=["stylist", "starts_at"], name="one_slot_per_stylist_start"),
            models.CheckConstraint(
                condition=models.Q(ends_at__gt=models.F("starts_at")),
                name="slot_ends_after_it_starts",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.stylist} at {self.starts_at:%Y-%m-%d %H:%M}"


class Booking(models.Model):
    """A customer's claim on one slot, for one service."""

    class Status(models.TextChoices):
        HELD = "held", "Held"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"

    slot = models.ForeignKey(Slot, on_delete=models.PROTECT, related_name="bookings")
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name="bookings")
    customer_name = models.CharField(max_length=100)
    customer_email = models.EmailField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.HELD)
    expires_at = models.DateTimeField(null=True, blank=True, help_text="A hold stops counting at this moment.")
    idempotency_key = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
        help_text="Sent by the client in the Idempotency-Key header. NULL when absent, so empty keys never clash.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            # The final guard against double booking: whatever the Python code
            # believes, the database refuses a second active booking for a slot.
            models.UniqueConstraint(
                fields=["slot"],
                condition=models.Q(status__in=["held", "confirmed"]),
                name="one_active_booking_per_slot",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.customer_name}: {self.service.name} with {self.slot}"


class InvalidTransition(Exception):
    """A payment was asked to jump to a status it cannot reach from where it is."""


class Payment(models.Model):
    """One attempt to charge a customer for a booking. Its status is a state machine."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"

    # The whole state machine in one place: from each status, where may it go?
    ALLOWED_TRANSITIONS: dict[str, set[str]] = {
        Status.PENDING: {Status.PAID, Status.FAILED},
        Status.PAID: {Status.REFUNDED},
        Status.FAILED: set(),
        Status.REFUNDED: set(),
    }

    booking = models.ForeignKey(Booking, on_delete=models.PROTECT, related_name="payments")
    amount = models.PositiveIntegerField(help_text="Whole rupees, copied from the service when the payment starts.")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    charge_id = models.CharField(max_length=100, blank=True, help_text="The payment provider's id for the charge.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            # The same trick as bookings: at most one payment in progress or paid per booking.
            models.UniqueConstraint(
                fields=["booking"],
                condition=models.Q(status__in=["pending", "paid"]),
                name="one_live_payment_per_booking",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.amount} rupees, {self.status}, for booking {self.booking_id}"

    def can_move_to(self, new_status: str) -> bool:
        return new_status in self.ALLOWED_TRANSITIONS[self.status]

    def move_to(self, new_status: str) -> None:
        """Change status and save, or raise InvalidTransition. The only way status changes."""
        if not self.can_move_to(new_status):
            raise InvalidTransition(f"A payment cannot go from {self.status} to {new_status}.")
        self.status = new_status
        self.save()
