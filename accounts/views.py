from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import CustomUserCreationForm, CustomAuthenticationForm
from bookings.models import Booking
from django.db.models import Count, Sum, Q
from django.utils import timezone
from datetime import timedelta
from rooms.models import Room

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful!')
            return redirect('home')
    else:
        form = CustomUserCreationForm()
    return render(request, 'accounts/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {username}!')
                return redirect('home')
    else:
        form = CustomAuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('home')

@login_required
def guest_dashboard(request):
    if request.user.profile.user_type != 'guest':
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    bookings = Booking.objects.filter(guest=request.user).order_by('-booking_date')
    return render(request, 'accounts/guest_dashboard.html', {'bookings': bookings})


@login_required
def staff_dashboard(request):
    """Staff dashboard with real statistics"""
    
    # Check if user is staff
    if request.user.profile.user_type != 'staff':
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    # Get today's date
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    # ===== STATS CARDS =====
    # Total Bookings
    total_bookings = Booking.objects.count()
    
    # Total Revenue (from paid bookings)
    total_revenue = Booking.objects.filter(
        payment_status='paid'
    ).aggregate(total=Sum('total_price'))['total'] or 0
    
    # Total Rooms
    total_rooms = Room.objects.count()
    
    # Available Rooms
    available_rooms = Room.objects.filter(is_available=True).count()
    
    # Today's Check-ins
    today_checkins = Booking.objects.filter(
        check_in=today,
        status='confirmed'
    ).count()
    
    # Today's Check-outs
    today_checkouts = Booking.objects.filter(
        check_out=today,
        status='checked_in'
    ).count()
    
    # ===== RECENT BOOKINGS =====
    recent_bookings = Booking.objects.select_related(
        'guest', 'room'
    ).order_by('-booking_date')[:10]
    
    # ===== RECENT ACTIVITIES =====
    # Combine different types of activities
    recent_activities = []
    
    # Recent bookings (last 7 days)
    new_bookings = Booking.objects.filter(
        booking_date__gte=week_ago
    ).select_related('guest', 'room').order_by('-booking_date')[:5]
    
    for booking in new_bookings:
        recent_activities.append({
            'timestamp': booking.booking_date,
            'title': 'New Booking Created',
           
            'user': booking.guest.username,
            'booking_ref': booking.booking_reference,
            'type': 'booking'
        })
    
    # Recent check-ins (last 7 days)
    recent_checkins = Booking.objects.filter(
        status='checked_in',
        updated_at__gte=week_ago
    ).select_related('guest', 'room').order_by('-updated_at')[:5]
    
    for booking in recent_checkins:
        recent_activities.append({
            'timestamp': booking.updated_at,
            'title': 'Guest Checked In',
           
            'user': 'System',
            'booking_ref': booking.booking_reference,
            'type': 'checkin'
        })
    
    # Recent check-outs (last 7 days)
    recent_checkouts = Booking.objects.filter(
        status='checked_out',
        updated_at__gte=week_ago
    ).select_related('guest', 'room').order_by('-updated_at')[:5]
    
    for booking in recent_checkouts:
        recent_activities.append({
            'timestamp': booking.updated_at,
            'title': 'Guest Checked Out',
            
            'user': 'System',
            'booking_ref': booking.booking_reference,
            'type': 'checkout'
        })
    
    # Sort activities by timestamp (most recent first)
    recent_activities.sort(key=lambda x: x['timestamp'], reverse=True)
    recent_activities = recent_activities[:10]  # Keep only 10 most recent
    
    # ===== CHART DATA =====
    # Weekly revenue (last 4 weeks)
    weekly_labels = []
    weekly_revenue = []
    
    for i in range(4):
        week_start = today - timedelta(days=(i+1)*7)
        week_end = today - timedelta(days=i*7)
        
        week_revenue = Booking.objects.filter(
            payment_status='paid',
            check_in__gte=week_start,
            check_in__lt=week_end
        ).aggregate(total=Sum('total_price'))['total'] or 0
        
        weekly_labels.append(f'Week {4-i}')
        weekly_revenue.insert(0, week_revenue)  # Insert at beginning to maintain order
    
    # Status distribution
    status_data = [
        Booking.objects.filter(status='confirmed').count(),
        Booking.objects.filter(status='pending').count(),
        Booking.objects.filter(status='checked_in').count(),
        Booking.objects.filter(status='cancelled').count(),
    ]
    
    context = {
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'total_rooms': total_rooms,
        'available_rooms': available_rooms,
        'today_checkins': today_checkins,
        'today_checkouts': today_checkouts,
        'recent_bookings': recent_bookings,
        'recent_activities': recent_activities,
        'weekly_revenue': weekly_revenue,
        'weekly_labels': weekly_labels,
        'status_data': status_data,
        'current_date': today,
    }
    
    return render(request, 'accounts/staff_dashboard.html', context)
