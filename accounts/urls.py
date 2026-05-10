from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('guest-dashboard/', views.guest_dashboard, name='guest_dashboard'),
    path('staff-dashboard/', views.staff_dashboard, name='staff_dashboard'),
]