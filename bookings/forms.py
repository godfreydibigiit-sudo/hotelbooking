from django import forms
from .models import Booking, Payment
from rooms.models import Room
from datetime import date

class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['room', 'check_in', 'check_out', 'guests_count', 'special_requests']
        widgets = {
            'check_in': forms.DateInput(attrs={'type': 'date', 'min': date.today()}),
            'check_out': forms.DateInput(attrs={'type': 'date'}),
            'special_requests': forms.Textarea(attrs={'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['room'].queryset = Room.objects.filter(is_available=True)
    
    def clean(self):
        cleaned_data = super().clean()
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')
        room = cleaned_data.get('room')
        
        if check_in and check_out:
            if check_in >= check_out:
                raise forms.ValidationError("Check-out date must be after check-in date.")
            
            if check_in < date.today():
                raise forms.ValidationError("Check-in date cannot be in the past.")
            
            # Check if room is available for these dates
            conflicting_bookings = Booking.objects.filter(
                room=room,
                status__in=['pending', 'confirmed', 'checked_in'],
                check_in__lt=check_out,
                check_out__gt=check_in
            )
            
            if conflicting_bookings.exists():
                raise forms.ValidationError("Room is not available for the selected dates.")
        
        return cleaned_data

class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['amount', 'payment_method', 'notes']
    
    def __init__(self, *args, **kwargs):
        self.booking = kwargs.pop('booking', None)
        super().__init__(*args, **kwargs)
        
    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if self.booking and amount > self.booking.total_price:
            raise forms.ValidationError(f"Payment amount cannot exceed total price ({self.booking.total_price} TZS)")
        return amount

class CheckInOutForm(forms.Form):
    action = forms.ChoiceField(choices=[('check_in', 'Check In'), ('check_out', 'Check Out')])
    notes = forms.CharField(widget=forms.Textarea, required=False)

class UpdatePaymentStatusForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['payment_status']
        