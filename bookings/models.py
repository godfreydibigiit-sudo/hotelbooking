from django.db import models
from django.contrib.auth.models import User
from rooms.models import Room
from datetime import date

class Booking(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('checked_in', 'Checked In'),
        ('checked_out', 'Checked Out'),
        ('cancelled', 'Cancelled'),
    )
    
    PAYMENT_STATUS = (
        ('unpaid', 'Unpaid'),
        ('paid', 'Paid'),
        ('partial', 'Partial Payment'),
    )
    
    booking_reference = models.CharField(max_length=20, unique=True, editable=False)
    guest = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='bookings')
    check_in = models.DateField()
    check_out = models.DateField()
    guests_count = models.IntegerField(default=1)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='unpaid')
    special_requests = models.TextField(blank=True)
    booking_date = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        if not self.booking_reference:
            # Generate booking reference
            import random
            import string
            ref = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            while Booking.objects.filter(booking_reference=ref).exists():
                ref = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            self.booking_reference = ref
        
        # Calculate total price
        nights = (self.check_out - self.check_in).days
        self.total_price = self.room.price_per_night * nights
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Booking {self.booking_reference} - {self.guest.username}"
    
    class Meta:
        ordering = ['-booking_date']
    
    @property
    def nights(self):
        return (self.check_out - self.check_in).days

class Payment(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateTimeField(auto_now_add=True)
    payment_method = models.CharField(max_length=50, choices=(
        ('cash', 'Cash'),
        ('card', 'Credit Card'),
        ('mobile', 'Mobile Money'),
    ))
    notes = models.TextField(blank=True)
    
    def __str__(self):
        return f"Payment for {self.booking.booking_reference} - {self.amount} TZS"
