from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Room
from .forms import RoomForm
from datetime import date
from bookings.models import Booking
from django.db.models import Q

def room_list(request):
    today = date.today()

    # Start with available rooms
    rooms = Room.objects.filter(is_available=True)

    # Find rooms currently booked (not cancelled and overlapping today)
    booked_rooms = Booking.objects.filter(
        Q(check_in__lte=today) &
        Q(check_out__gt=today) &
        ~Q(status='cancelled')
    ).values_list('room_id', flat=True)

    # Exclude booked rooms
    rooms = rooms.exclude(id__in=booked_rooms)

    return render(request, 'rooms/room_list.html', {'rooms': rooms})

def room_detail(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    return render(request, 'rooms/room_detail.html', {'room': room})

@login_required
def add_room(request):
    if request.user.profile.user_type != 'staff':
        messages.error(request, 'Only staff can add rooms.')
        return redirect('home')
    
    if request.method == 'POST':
        form = RoomForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Room added successfully!')
            return redirect('rooms:room_list')
    else:
        form = RoomForm()
    return render(request, 'rooms/room_form.html', {'form': form, 'action': 'Add'})

@login_required
def edit_room(request, room_id):
    if request.user.profile.user_type != 'staff':
        messages.error(request, 'Only staff can edit rooms.')
        return redirect('home')
    
    room = get_object_or_404(Room, id=room_id)
    if request.method == 'POST':
        form = RoomForm(request.POST, request.FILES, instance=room)
        if form.is_valid():
            form.save()
            messages.success(request, 'Room updated successfully!')
            return redirect('rooms:room_detail', room_id=room.id)
    else:
        form = RoomForm(instance=room)
    return render(request, 'rooms/room_form.html', {'form': form, 'action': 'Edit'})

@login_required
def delete_room(request, room_id):
    if request.user.profile.user_type != 'staff':
        messages.error(request, 'Only staff can delete rooms.')
        return redirect('home')
    
    room = get_object_or_404(Room, id=room_id)
    if request.method == 'POST':
        room.delete()
        messages.success(request, 'Room deleted successfully!')
        return redirect('rooms:room_list')
    return render(request, 'rooms/room_confirm_delete.html', {'room': room})

@login_required
def toggle_availability(request, room_id):
    if request.user.profile.user_type != 'staff':
        messages.error(request, 'Only staff can change room availability.')
        return redirect('home')
    
    room = get_object_or_404(Room, id=room_id)
    room.is_available = not room.is_available
    room.save()
    messages.success(request, f"Room {room.room_number} availability updated.")
    return redirect('rooms:room_detail', room_id=room.id)