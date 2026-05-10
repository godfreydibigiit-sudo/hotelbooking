from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import Booking, Payment
from .forms import BookingForm, PaymentForm, CheckInOutForm, UpdatePaymentStatusForm
from rooms.models import Room
from datetime import date
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
import json

@login_required
def create_booking(request, room_id=None):
    if request.user.profile.user_type != 'guest':
        messages.error(request, 'Only guests can make bookings.')
        return redirect('home')
    
    room = None
    if room_id:
        room = get_object_or_404(Room, id=room_id, is_available=True)
    
    if request.method == 'POST':
        form = BookingForm(request.POST, user=request.user)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.guest = request.user
            booking.save()
            messages.success(request, f'Booking created successfully! Reference: {booking.booking_reference}')
            return redirect('bookings:booking_detail', booking_id=booking.id)
    else:
        initial = {}
        if room:
            initial['room'] = room
        form = BookingForm(user=request.user, initial=initial)
    
    return render(request, 'bookings/booking_form.html', {'form': form})

@login_required
def booking_detail(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Check if user has permission to view this booking
    if request.user != booking.guest and request.user.profile.user_type != 'staff':
        messages.error(request, 'You do not have permission to view this booking.')
        return redirect('home')
    
    # Calculate payment information
    payments = booking.payments.all().order_by('-payment_date')
    total_paid = sum(payment.amount for payment in payments)
    balance = booking.total_price - total_paid
    
    # Calculate payment percentage for progress bar
    if booking.total_price > 0:
        payment_percentage = (total_paid / booking.total_price) * 100
    else:
        payment_percentage = 0
    
    # Get recent activity for this booking (optional)
    activities = []
    
    # Add booking creation activity
    activities.append({
        'timestamp': booking.booking_date,
        'title': 'Booking Created',
        'description': f'Booking #{booking.booking_reference} was created',
        'user': booking.guest.username,
    })
    
    # Add status change activities based on timestamps
    if booking.status == 'confirmed' or booking.status == 'checked_in' or booking.status == 'checked_out':
        activities.append({
            'timestamp': booking.updated_at,
            'title': f'Booking {booking.get_status_display()}',
            'description': f'Booking status changed to {booking.get_status_display()}',
            'user': 'System',
        })
    
    # Add payment activities
    for payment in payments:
        activities.append({
            'timestamp': payment.payment_date,
            'title': 'Payment Received',
            'description': f'Payment of {payment.amount} TZS received via {payment.get_payment_method_display()}',
            'user': 'System',
        })
    
    # Sort activities by timestamp (most recent first)
    activities.sort(key=lambda x: x['timestamp'], reverse=True)
    
    context = {
        'booking': booking,
        'payments': payments,
        'total_paid': total_paid,
        'balance': balance,
        'payment_percentage': round(payment_percentage, 1),
        'activities': activities[:10],  # Last 10 activities
        'is_fully_paid': balance <= 0,
        'can_check_in': booking.status == 'confirmed' and balance <= 0,
        'can_check_out': booking.status == 'checked_in',
        'can_cancel': booking.status not in ['cancelled', 'checked_out'],
        'can_confirm': booking.status == 'pending' and request.user.profile.user_type == 'staff',
    }
    
    return render(request, 'bookings/booking_detail.html', context)

@login_required
def my_bookings(request):
    if request.user.profile.user_type != 'guest':
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    bookings = Booking.objects.filter(guest=request.user).order_by('-booking_date')
    return render(request, 'bookings/my_bookings.html', {'bookings': bookings})
@login_required
def update_booking(request, booking_id):
    """Update an existing booking"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Check if user owns this booking
    if request.user != booking.guest:
        messages.error(request, 'You do not have permission to update this booking.')
        return redirect('home')
    
    # Check if booking can be updated
    if booking.status not in ['pending', 'confirmed']:
        messages.error(request, f'This booking cannot be updated because it is {booking.get_status_display()}.')
        return redirect('bookings:booking_detail', booking_id=booking.id)
    
    if request.method == 'POST':
        form = BookingForm(request.POST, instance=booking, user=request.user)
        if form.is_valid():
            # Check if dates have changed and if room is still available
            new_check_in = form.cleaned_data['check_in']
            new_check_out = form.cleaned_data['check_out']
            
            # Check for conflicting bookings (excluding current one)
            conflicting = Booking.objects.filter(
                room=booking.room,
                status__in=['pending', 'confirmed', 'checked_in'],
                check_in__lt=new_check_out,
                check_out__gt=new_check_in
            ).exclude(id=booking.id)
            
            if conflicting.exists():
                messages.error(request, 'Room is not available for the selected dates.')
            else:
                form.save()
                messages.success(request, 'Booking updated successfully!')
                return redirect('bookings:booking_detail', booking_id=booking.id)
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = BookingForm(instance=booking, user=request.user)
    
    # Pass room data for JavaScript
    room = booking.room
    
    context = {
        'form': form,
        'booking': booking,
        'room': booking.room,
        'update': True,
    }
    return render(request, 'bookings/booking_form.html', context)

@login_required
def cancel_booking(request, booking_id):
    """Regular view for cancelling a booking (redirects)"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Check permissions
    is_owner = request.user == booking.guest
    is_staff = request.user.profile.user_type == 'staff'
    
    if not (is_owner or is_staff):
        messages.error(request, 'You do not have permission to cancel this booking.')
        return redirect('home')
    
    # Check if booking can be cancelled
    if booking.status in ['cancelled', 'checked_out']:
        messages.error(request, f'This booking cannot be cancelled because it is already {booking.get_status_display()}.')
        return redirect('bookings:booking_detail', booking_id=booking.id)
    
    if booking.status == 'checked_in':
        messages.error(request, 'Cannot cancel a booking after check-in. Please check out first.')
        return redirect('bookings:booking_detail', booking_id=booking.id)
    
    if request.method == 'POST':
        reason = request.POST.get('reason', '')
        
        # Update booking status
        booking.status = 'cancelled'
        booking.save()
        
        messages.success(request, 'Booking cancelled successfully!')
        
        # Redirect based on user type
        if is_staff:
            return redirect('bookings:staff_bookings_list')
        else:
            return redirect('bookings:my_bookings')
    
    # GET request - show confirmation page
    context = {
        'booking': booking,
    }
    return render(request, 'bookings/cancel_booking.html', context)

@login_required
def process_payment(request, booking_id):
    """
    Process payment for a booking (staff only)
    """
    # Check if user is staff
    if not request.user.is_staff and request.user.profile.user_type != 'staff':
        messages.error(request, 'Access denied. Staff only area.')
        return redirect('home')
    
    booking = get_object_or_404(Booking, id=booking_id)
    
    if request.method == 'POST':
        form = PaymentForm(request.POST)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.booking = booking
            payment.save()
            
            # Update booking payment status
            total_paid = sum(p.amount for p in booking.payments.all())
            if total_paid >= booking.total_price:
                booking.payment_status = 'paid'
            elif total_paid > 0:
                booking.payment_status = 'partial'
            else:
                booking.payment_status = 'unpaid'
            booking.save()
            
            messages.success(request, f'Payment of {payment.amount} TZS processed successfully.')
            return redirect('bookings:booking_detail', booking_id=booking.id)
    else:
        form = PaymentForm()
    
    context = {
        'form': form,
        'booking': booking,
    }
    return render(request, 'bookings/payment_form.html', context)

@login_required
def check_in_out(request, booking_id):
    if request.user.profile.user_type != 'staff':
        messages.error(request, 'Only staff can perform check-in/out.')
        return redirect('home')
    
    booking = get_object_or_404(Booking, id=booking_id)
    
    if request.method == 'POST':
        form = CheckInOutForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data['action']
            if action == 'check_in':
                booking.status = 'checked_in'
                messages.success(request, f'Guest checked in successfully for booking {booking.booking_reference}')
            else:
                booking.status = 'checked_out'
                messages.success(request, f'Guest checked out successfully from booking {booking.booking_reference}')
            booking.save()
            return redirect('bookings:booking_detail', booking_id=booking.id)
    else:
        form = CheckInOutForm()
    
    return render(request, 'bookings/check_in_out.html', {
        'form': form,
        'booking': booking
    })

@login_required
def update_payment_status(request, booking_id):
    if request.user.profile.user_type != 'staff':
        messages.error(request, 'Only staff can update payment status.')
        return redirect('home')
    
    booking = get_object_or_404(Booking, id=booking_id)
    
    if request.method == 'POST':
        form = UpdatePaymentStatusForm(request.POST, instance=booking)
        if form.is_valid():
            form.save()
            messages.success(request, f'Payment status updated to {booking.get_payment_status_display()}')
            return redirect('bookings:booking_detail', booking_id=booking.id)
    else:
        form = UpdatePaymentStatusForm(instance=booking)
    
    return render(request, 'bookings/update_payment_status.html', {
        'form': form,
        'booking': booking
    })

@login_required
def staff_bookings_list(request):
    """
    Staff view to see all bookings with filtering and pagination
    """
    # Check if user is staff
    if not request.user.is_staff and request.user.profile.user_type != 'staff':
        messages.error(request, 'Access denied. Staff only area.')
        return redirect('home')
    
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    payment_filter = request.GET.get('payment', '')
    search_query = request.GET.get('search', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Base queryset
    bookings = Booking.objects.all().select_related('guest', 'room').order_by('-booking_date')
    
    # Apply filters
    if status_filter:
        bookings = bookings.filter(status=status_filter)
    
    if payment_filter:
        bookings = bookings.filter(payment_status=payment_filter)
    
    if search_query:
        bookings = bookings.filter(
            Q(booking_reference__icontains=search_query) |
            Q(guest__username__icontains=search_query) |
            Q(guest__email__icontains=search_query) |
            Q(guest__first_name__icontains=search_query) |
            Q(guest__last_name__icontains=search_query) |
            Q(room__room_number__icontains=search_query)
        )
    
    if date_from:
        bookings = bookings.filter(check_in__gte=date_from)
    
    if date_to:
        bookings = bookings.filter(check_out__lte=date_to)
    
    # Get statistics for the dashboard
    total_bookings = bookings.count()
    total_revenue = bookings.aggregate(total=Sum('total_price'))['total'] or 0
    pending_count = bookings.filter(status='pending').count()
    confirmed_count = bookings.filter(status='confirmed').count()
    checked_in_count = bookings.filter(status='checked_in').count()
    checked_out_count = bookings.filter(status='checked_out').count()
    cancelled_count = bookings.filter(status='cancelled').count()
    
    # Pagination
    paginator = Paginator(bookings, 20)  # Show 20 bookings per page
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'bookings': page_obj,
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'pending_count': pending_count,
        'confirmed_count': confirmed_count,
        'checked_in_count': checked_in_count,
        'checked_out_count': checked_out_count,
        'cancelled_count': cancelled_count,
        'status_filter': status_filter,
        'payment_filter': payment_filter,
        'search_query': search_query,
        'date_from': date_from,
        'date_to': date_to,
        'is_paginated': paginator.num_pages > 1,
        'page_obj': page_obj,
        'paginator': paginator,
    }
    
    return render(request, 'bookings/staff_bookings_list.html', context)

@login_required
@require_POST
def cancel_booking_api(request, booking_id):
    """API endpoint to cancel a booking (returns JSON)"""
    try:
        booking = get_object_or_404(Booking, id=booking_id)
        
        # Parse JSON data
        data = json.loads(request.body) if request.body else {}
        reason = data.get('reason', '')
        
        # Check permissions
        is_owner = request.user == booking.guest
        is_staff = request.user.profile.user_type == 'staff'
        
        if not (is_owner or is_staff):
            return JsonResponse({
                'success': False,
                'error': 'You do not have permission to cancel this booking.'
            }, status=403)
        
        # Check if booking can be cancelled
        if booking.status in ['cancelled', 'checked_out']:
            return JsonResponse({
                'success': False,
                'error': f'This booking cannot be cancelled because it is already {booking.get_status_display()}.'
            }, status=400)
        
        if booking.status == 'checked_in':
            return JsonResponse({
                'success': False,
                'error': 'Cannot cancel a booking after check-in. Please check out first.'
            }, status=400)
        
        # Update booking status
        booking.status = 'cancelled'
        booking.save()
        
        # Log the cancellation reason if provided
        if reason:
            # You could save this to a separate model if needed
            print(f"Booking {booking.booking_reference} cancelled. Reason: {reason}")
        
        return JsonResponse({
            'success': True,
            'message': 'Booking cancelled successfully',
            'booking': {
                'id': booking.id,
                'reference': booking.booking_reference,
                'status': booking.status,
                'status_display': booking.get_status_display()
            }
        })
        
    except Booking.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Booking not found.'
        }, status=404)
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data.'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


