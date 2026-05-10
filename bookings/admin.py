from django.contrib import admin
from .models import Booking, Payment

class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('booking_reference', 'guest', 'room', 'check_in', 'check_out', 'status', 'payment_status')
    list_filter = ('status', 'payment_status', 'check_in', 'check_out')
    search_fields = ('booking_reference', 'guest__username', 'room__room_number')
    readonly_fields = ('booking_reference', 'total_price', 'booking_date')
    inlines = [PaymentInline]

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('booking', 'amount', 'payment_date', 'payment_method')
    list_filter = ('payment_method', 'payment_date')
    search_fields = ('booking__booking_reference',)
