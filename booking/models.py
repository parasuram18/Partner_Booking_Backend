from django.db import models
from users.models import CustomUser
from django.contrib.postgres.fields import JSONField
# Create your models here.

class TimeSlot(models.Model):
    partner = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'partner'},
        related_name='slots'
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "time_slot"
        unique_together = ('partner', 'date', 'start_time')


class Booking(models.Model):
    slot = models.OneToOneField(
        TimeSlot,
        on_delete=models.CASCADE,
        related_name='booking'
    )
    consumer = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'consumer'},
        related_name='bookings'
    )
    status = models.CharField(max_length=20, default='in_progress')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "booking"


class Payment(models.Model):

# {
#   "event_id": "evt_123",
#   "payment_id": "pay_456",
#   "status": "success",
#   "booking_id": 10,
#   "amount": 500
# }

    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("success", "Success"),
        ("failed", "Failed"),
        ("refunded", "Refunded"),
        ("partial_refunded", "Partial Refunded"),
    )

    booking = models.OneToOneField(
        Booking,
        on_delete=models.CASCADE,
        related_name="payment"
    )

    provider = models.CharField(max_length=50)  # stripe, razorpay, etc.

    provider_payment_id = models.CharField(max_length=255,unique=True)  # IMPORTANT for idempotency

    # provider_event_id = models.CharField(
    #     max_length=255,
    #     unique=True,
    #     null=True,
    #     blank=True
    # )  # webhook event ID

    amount = models.DecimalField(max_digits=10, decimal_places=2)

    currency = models.CharField(max_length=10, default="INR")

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    raw_response = JSONField(null=True, blank=True)

    refunded_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Refund(models.Model):

    payment = models.ForeignKey(
        Payment,
        on_delete=models.CASCADE,
        related_name="refunds"
    )

    provider_refund_id = models.CharField(
        max_length=255,
        unique=True
    )

    amount = models.DecimalField(max_digits=10, decimal_places=2)

    status = models.CharField(max_length=20)

    created_at = models.DateTimeField(auto_now_add=True)
