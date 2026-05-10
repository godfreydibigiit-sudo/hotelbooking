from django import forms
from .models import Room

class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = '__all__'
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'price_per_night': forms.NumberInput(attrs={'step': '1000'}),
        }
    
    def clean_room_number(self):
        room_number = self.cleaned_data.get('room_number')
        if self.instance.pk:
            if Room.objects.exclude(pk=self.instance.pk).filter(room_number=room_number).exists():
                raise forms.ValidationError("Room number already exists.")
        else:
            if Room.objects.filter(room_number=room_number).exists():
                raise forms.ValidationError("Room number already exists.")
        return room_number