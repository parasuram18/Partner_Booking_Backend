from django.shortcuts import render

# Create your views here.

from django.db import transaction, IntegrityError
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
import stripe

from booking.models import Booking, TimeSlot
from django.db.models import Count, Q


from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from users.models import CustomUser
from .models import Payment, Refund, TimeSlot
from .serializers import TimeSlotSerializer
from users.utils import get_role_from_token
from decimal import Decimal
from django.conf import settings
import traceback

class TimeSlotAPIView(APIView):
    # permission_classes = [IsAuthenticated]

    def check_partner_role(self, request):
        user_role = request.user.role #get_role_from_token(request)
        if user_role != "partner":
            return False
        return True

    def get(self, request, pk=None):
        if not self.check_partner_role(request):
            return Response(
                {"error": "Only partners can access time slots"},
                status=status.HTTP_403_FORBIDDEN
            )

        if pk:
            slot = get_object_or_404(TimeSlot, pk=pk, partner=request.user)
            serializer = TimeSlotSerializer(slot)
            return Response(serializer.data)

        slots = TimeSlot.objects.filter(partner=request.user)
        serializer = TimeSlotSerializer(slots, many=True)
        return Response(serializer.data)


    def post(self, request):
        try:
            if not self.check_partner_role(request):
                return Response(
                    {"error": "Only partners can create time slots"},
                    status=status.HTTP_403_FORBIDDEN
                )

            serializer = TimeSlotSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save(partner=request.user)
                return Response(serializer.data, status=status.HTTP_201_CREATED)

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except IntegrityError:
            return Response({"error":"slot already registered try a different time range"}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"error":f"something went wrong {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, pk):
        if not self.check_partner_role(request):
            return Response(
                {"error": "Only partners can update time slots"},
                status=status.HTTP_403_FORBIDDEN
            )

        slot = get_object_or_404(TimeSlot, pk=pk, partner=request.user)
        serializer = TimeSlotSerializer(slot, data=request.data)

        if serializer.is_valid():
            serializer.save(partner=request.user)
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        if not self.check_partner_role(request):
            return Response(
                {"error": "Only partners can delete time slots"},
                status=status.HTTP_403_FORBIDDEN
            )

        slot = get_object_or_404(TimeSlot, pk=pk, partner=request.user)
        slot.is_active = False
        slot.save()

        return Response(
            {"message": "Time slot deleted successfully"},
            status=status.HTTP_204_NO_CONTENT
        )


class CheckAvailablePartner(APIView):

    def assign_best_partner(self, city, date, start_time, end_time):

        partners = CustomUser.objects.filter(
            role="partner",
            address__city=city,
            is_active=True
        )

        available_partners = []

        for partner in partners:

            overlapping = TimeSlot.objects.filter(
                partner=partner,
                date=date,
                is_active=True
            ).filter(
                Q(start_time__gte=start_time) &
                Q(end_time__lte=end_time)
            ).exists()

            if overlapping:
                available_partners.append(partner)

        if not available_partners:
            return None

        available_partners = CustomUser.objects.filter(
            id__in=[p.id for p in available_partners]
        ).annotate(
            active_workload=Count(
                "bookings",
                filter=Q(bookings__status="confirmed")
            )
        ).order_by("active_workload", "date_joined")

        return available_partners.first().id


    def get(self, request):
        try:
            city = request.data.get("city")
            date = request.data.get("date")
            start_time = request.data.get("start_time")
            end_time = request.data.get("end_time")

            partner_id = self.assign_best_partner(
                city, date, start_time, end_time
            )

            if not partner_id:
                return Response(
                    {"error": "No partner available"},
                    status=400
                )
            print(partner_id)
            
            available_slot = TimeSlot.objects.filter(
                partner_id=partner_id,
                date=date,
                is_active=True,
                start_time__gte=start_time,
                end_time__lte=end_time,
                booking__isnull=True
            )

            serializer = TimeSlotSerializer(available_slot, many=True)

            return Response(data=serializer.data)

        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({"error": f"{str(e)}"})

@api_view(['POST'])

def create_booking(request):

    slot_id = request.data.get("slot_id")
    user = request.user

    if user.role != "consumer":
        return Response({"status":"error", "message": "Only consumers can book"}, status=status.HTTP_403_FORBIDDEN)

    try:
        with transaction.atomic():

            # Lock slot row
            slot = TimeSlot.objects.select_for_update().get(id=slot_id)

            if not slot.is_active:
                return Response({"error": "Slot inactive"}, status=status.HTTP_400_BAD_REQUEST)

            # Check if already booked
            if hasattr(slot, 'booking'):
                return Response({"error": "Slot already booked"}, status=status.HTTP_400_BAD_REQUEST)

            booking_obj = Booking(
                slot=slot,
                consumer=user,
                status = 'in_progress'
            )
            booking_obj.save()

        return Response({"status": "success", "message": "Booking successful", "booling_id":booking_obj.id}, status=status.HTTP_201_CREATED)

    except TimeSlot.DoesNotExist:
        return Response({"status": "error", "message": "Invalid slot"}, status=status.HTTP_404_NOT_FOUND)

    except IntegrityError:
        return Response({"status": "error", "message": "Slot already booked"}, status=status.HTTP_400_BAD_REQUEST)

@api_view(["POST"])
def create_payment(request):
    try:
        data = request.data
        booking_id = data.get('booking_id')
        amount = data.get('amount', 0)

        booking = Booking.objects.get(id=booking_id)

        if booking.status == "confirmed":
            return Response({"error": "Already paid"}, status=status.HTTP_400_BAD_REQUEST)
        
        stripe.api_key = settings.STRIPE_API_KEY

        payment_intent = stripe.PaymentIntent.create(
            amount=int(amount * 100), # in paisa
            currency="inr",
            metadata={"booking_id": booking.id}
        )

        payment_obj = Payment(
            booking=booking,
            provider="stripe",
            provider_payment_id=payment_intent["id"],
            provider_event_id=f"payment_evt_{booking.id}",
            amount=amount,
            status="pending"
        )
        payment_obj.save()

        return Response({
            "client_secret": payment_intent["client_secret"],
            "event_id" : payment_obj.provider_event_id,
            "payment_id" : payment_intent["id"],
            "booking_id" : booking.id,
            "payment_status" : payment_obj.status
        }, status=status.HTTP_201_CREATED)
    
    except Exception as e:
        traceback.print_exc()
        return Response({"status":"error", "message":f"{str(e)}"}, status=status.HTTP_400_BAD_REQUEST)


class PaymentWebhookAPIView(APIView):
    permission_classes = []

    def post(self, request):

        event = request.data

        event_id = event.get("id")
        event_type = event.get("type")

        payment_data = event.get("data", {}).get("object", {})

        payment_id = payment_data.get("id")
        amount = payment_data.get("amount")
        booking_id = payment_data.get("metadata", {}).get("booking_id")

        try:

            if event["type"] == "charge.refunded":

                refund_id = event["data"]["object"]["id"]

                with transaction.atomic():

                    refund = Refund.objects.select_for_update().get(
                        provider_refund_id=refund_id
                    )

                    refund.status = "succeeded"
                    refund.save()

                    payment = refund.payment
                    payment.refunded_amount += refund.amount

                    if payment.refunded_amount == payment.amount:
                        payment.status = "refunded"
                        payment.booking.status = "cancelled"
                    else:
                        payment.status = "partial_refunded"
                        payment.booking.status = "cancelled"

                    payment.save()
                    payment.booking.save()
                return Response({"status": "amount refunded and booking cancelled"})
            else:
                with transaction.atomic():

                    # Idempotency check
                    if Payment.objects.filter(provider_payment_id=event_id).exists():
                        return Response({"message": "Payment Already processed"})

                    booking = Booking.objects.select_for_update().get(id=booking_id)

                    payment = Payment.objects.select_for_update().get(
                        provider_payment_id=payment_id
                    )

                    payment.provider_event_id = event_id

                    if event_type == "payment_intent.succeeded":
                        payment.status = "success"
                        booking.status = "confirmed"

                    elif event_type == "payment_intent.payment_failed":
                        payment.status = "failed"
                        booking.status = "payment_failed"


                    payment.save()
                    booking.save()

                return Response({"status": "Payment processed"})

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
def cancel_booking(request):

    booking_id = request.data.get("booking_id")
    user = request.user

    try:
        with transaction.atomic():

            booking = Booking.objects.select_for_update().get(
                id=booking_id,
                consumer=user
            )

            if booking.status not in ["confirmed"]:
                return Response(
                    {"error": "Cannot cancel"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            payment = booking.payment
            
            if not payment:
                return Response({"error": "No payment found"}, status=status.HTTP_400_BAD_REQUEST)

            # 50% refund
            refund_amount = payment.amount * Decimal("0.5")

            # call Stripe Refund API
    
            stripe.api_key = settings.STRIPE_API_KEY
            stripe_refund = stripe.Refund.create(
                payment_intent=payment.provider_payment_id,
                amount=int(refund_amount * 100)
            )

            refund_obj = Refund(
                payment=payment,
                provider_refund_id=stripe_refund["id"],
                amount=refund_amount,
                status="pending"
            )
            refund_obj.save()

            booking.status = "cancellation_pending"
            booking.save()

        return Response({"message": "Refund initiated"})

    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)