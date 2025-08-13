from django.conf import settings
from django.contrib import admin

from .models import Supplier, InfoService, MailService, ProxyService
from .tasks.proxy_service import resync_proxy_account_count
from .tasks.mail_service import scan_mail_account, check_gmail_live_die

# Register your models here.
@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ["name", "phone"]
    search_fields = ('name',)


@admin.register(InfoService)
class InfoServiceAdmin(admin.ModelAdmin):
    list_display = ["name", "ssn", "city", "zipcode", "state", "supplier"]
    search_fields = ('name',)


@admin.register(MailService)
class MailServiceAdmin(admin.ModelAdmin):
    list_display = ["username", "password", "mail_2fa", "supplier"]
    search_fields = ('username',)
    actions = ("scan_mail", "check_gmail_live_die")

    def scan_mail(self, request, queryset):
        if settings.DEBUG:
            scan_mail_account()
        else:
            scan_mail_account.delay()

    def check_gmail_live_die(self, request, queryset):
        if settings.DEBUG:
            check_gmail_live_die()
        else:
            check_gmail_live_die.delay()


@admin.register(ProxyService)
class ProxyServiceAdmin(admin.ModelAdmin):
    list_display = ["ip", "port", "username", "city", "region", "country", "supplier"]
    search_fields = ('ip',)
    actions = ("resync_proxy_account_count")

    def resync_proxy_account_count(self, request, queryset):
        if settings.DEBUG:
            resync_proxy_account_count()
        else:
            resync_proxy_account_count.delay()
