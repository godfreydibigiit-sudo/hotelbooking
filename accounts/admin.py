from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import Profile

class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Profile'
    extra = 0
    max_num = 1
    # Don't require the profile to be saved separately
    def has_add_permission(self, request, obj=None):
        return False

class CustomUserAdmin(UserAdmin):
    inlines = (ProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'get_user_type', 'is_staff')
    list_select_related = ('profile',)
    
    def get_user_type(self, instance):
        try:
            return instance.profile.user_type
        except Profile.DoesNotExist:
            return 'Not set'
    get_user_type.short_description = 'User Type'
    
    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        # Ensure profile exists
        if not hasattr(form.instance, 'profile'):
            Profile.objects.get_or_create(user=form.instance)

# Unregister and register again
try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass
admin.site.register(User, CustomUserAdmin)