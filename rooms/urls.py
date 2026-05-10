from django.urls import path
from . import views

app_name = 'rooms'

urlpatterns = [
    path('', views.room_list, name='room_list'),
    path('<int:room_id>/', views.room_detail, name='room_detail'),
    path('add/', views.add_room, name='add_room'),
    path('<int:room_id>/edit/', views.edit_room, name='edit_room'),
    path('<int:room_id>/delete/', views.delete_room, name='delete_room'),
    path('<int:room_id>/toggle-availability/', views.toggle_availability, name='toggle_availability'),
]