from django.contrib import admin
from .models import FingerBrowser, BrowserTag
from .views import delete_finger_empty
from django.conf import settings


@admin.register(FingerBrowser)
class FingerBrowserAdmin(admin.ModelAdmin):
    list_display = ["firebase_id", "profile_name", "webgl", "user", ]
    search_fields = ["firebase_id", "profile_name"]
    list_filter = ('proxy_type', )
    actions = ("delete_finger_empty",)

    def delete_finger_empty(self, request, queryset):
        delete_finger_empty()


@admin.register(BrowserTag)
class FingerBrowserAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", ]
    search_fields = ["name", ]
