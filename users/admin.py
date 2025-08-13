from django.contrib import admin
from django.contrib.auth import admin as auth_admin
from django.contrib.auth import get_user_model
from .models import ExternalIP

User = get_user_model()


@admin.register(User)
class UserAdmin(auth_admin.UserAdmin):
    list_display = ["username", "name", "role", ]
    search_fields = ["name", "username", "email"]
    # fieldsets = (
    #     (('Role'), {'fields': ('role', )}),
    # )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fieldsets += (('Role', 'BOD', 'Image', 'Permission Cutoff Date'), {'fields': ('role', 'bod', 'image', 'permission_cutoff_date')}),

# @admin.register(UserCustom)
# class UserCustomAdmin(auth_admin.UserAdmin):
#     list_display = ["username", "name", ]
#     search_fields = ["name"]


@admin.register(ExternalIP)
class ExternalIPAdmin(admin.ModelAdmin):
    list_display = ["team_name", "service", "mac", ]
    search_fields = ["team_name", "service", "mac"]
