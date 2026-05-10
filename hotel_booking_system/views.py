from django.shortcuts import render
from django.utils import timezone
from django.db.models import Q
from rooms.models import Room
from bookings.models import Booking


def home(request):
    """Home page showing ONLY truly available rooms"""
    today = timezone.now().date()

    # Get all room IDs that are currently booked (active bookings)
    booked_room_ids = Booking.objects.filter(
        status__in=['pending', 'confirmed', 'checked_in'],
        check_out__gt=today   # booking still active
    ).values_list('room_id', flat=True)

    # Exclude booked rooms
    available_rooms = Room.objects.exclude(id__in=booked_room_ids)

    # Limit results for homepage
    rooms = available_rooms[:6]

    # Featured rooms
    featured_rooms = available_rooms[:3]

    # Stats
    total_rooms = Room.objects.count()
    available_count = available_rooms.count()

    # Staff info
    today_checkins = 0
    if request.user.is_authenticated and hasattr(request.user, 'profile') and request.user.profile.user_type == 'staff':
        today_checkins = Booking.objects.filter(
            check_in=today,
            status='confirmed'
        ).count()

    context = {
        'rooms': rooms,
        'featured_rooms': featured_rooms,
        'total_rooms': total_rooms,
        'available_count': available_count,
        'today_checkins': today_checkins,
        'today': today,
    }

    return render(request, 'home.html', context)