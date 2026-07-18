from django.urls import path
from .views import TimeSlotAPIView, CheckAvailablePartner,create_booking, PaymentWebhookAPIView, create_payment, cancel_booking

urlpatterns = [

    path("time_slots/", TimeSlotAPIView.as_view(), name="view_slots"),

    path("time_slots/<int:pk>/", TimeSlotAPIView.as_view(), name="edit_slots"),

    path("check/partner/", CheckAvailablePartner.as_view(), name="check_available_partner"),

    path("book/", create_booking, name="create_booking"),

    path("create/payment/", create_payment, name="create_payment"),

    path("payment/webhook/", PaymentWebhookAPIView.as_view(), name="payment_webhook"),

    path("cancel/", cancel_booking, name="cancel_booking"),

]
