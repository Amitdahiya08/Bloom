"""
Emails to customers. Called through transaction.on_commit(), so a customer is
only ever told about something that was really saved.
"""
from django.core.mail import send_mail
from django.utils import timezone

from salon.models import Booking


def describe(booking: Booking) -> str:
    starts = timezone.localtime(booking.slot.starts_at)
    return f"{booking.service.name} with {booking.slot.stylist.name} on {starts:%d %b %Y at %H:%M}"


def send_booking_confirmed(booking: Booking) -> None:
    send_mail(
        subject="Your Bloom Salon booking is confirmed",
        message=f"Hi {booking.customer_name},\n\nSee you soon: {describe(booking)}.\n",
        from_email=None,
        recipient_list=[booking.customer_email],
    )


def send_booking_cancelled(booking: Booking, *, refunded_amount: int | None) -> None:
    refund_line = f"We have refunded {refunded_amount} rupees.\n" if refunded_amount else ""
    send_mail(
        subject="Your Bloom Salon booking is cancelled",
        message=f"Hi {booking.customer_name},\n\nYour booking ({describe(booking)}) is cancelled.\n{refund_line}",
        from_email=None,
        recipient_list=[booking.customer_email],
    )
