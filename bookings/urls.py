from django.urls import path
from . import views

app_name = 'bookings'

urlpatterns = [
    path('create/', views.create_booking, name='create_booking'),
    path('create/<int:room_id>/', views.create_booking, name='create_booking_with_room'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('<int:booking_id>/', views.booking_detail, name='booking_detail'),
    path('<int:booking_id>/update/', views.update_booking, name='update_booking'),
    path('<int:booking_id>/cancel/', views.cancel_booking, name='cancel_booking'),
    path('<int:booking_id>/payment/', views.process_payment, name='process_payment'),
    path('<int:booking_id>/check-in-out/', views.check_in_out, name='check_in_out'),
    path('<int:booking_id>/update-payment-status/', views.update_payment_status, name='update_payment_status'),
    path('staff/', views.staff_bookings_list, name='staff_bookings_list'),
    path('create/', views.create_booking, name='booking_create'),
    path('create/<int:room_id>/', views.create_booking, name='booking_create_with_room'),
    path('api/<int:booking_id>/cancel/', views.cancel_booking_api, name='cancel_booking_api'),
    
    
]