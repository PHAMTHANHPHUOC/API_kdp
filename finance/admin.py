from django.contrib import admin
from .models import FService, ReceivingBank, TransactionUpload, Transaction
from .tasks.ggsheet import sync_finance_service_on_ggsheet, sync_receive_bank_on_ggsheet, \
    map_bank_with_kdp_account_on_ggsheet
from .tasks.transaction import read_transaction_csv
from django.conf import settings
from .tasks.transaction import find_kdp_payment
from .tasks.receiving_bank import sync_total_accounts_per_bank_number


@admin.register(FService)
class FServiceAdmin(admin.ModelAdmin):
    list_display = ["id", "email", "name", "provider", "status"]
    search_fields = ("email", )
    actions = ('sync_account_by_ggsheet', )

    def sync_account_by_ggsheet(self, request, queryset):
        sync_finance_service_on_ggsheet.delay()


@admin.register(ReceivingBank)
class ReceivingBankAdmin(admin.ModelAdmin):
    list_display = ["id", "bank_number", "routing", "service", "bank_country", "iban", "bic"]
    search_fields = ("bank_number", "service__email")
    list_filter = ("bank_country", "service__provider", "currency")
    actions = ('sync_bank_on_ggsheet', 'sync_total_accounts_per_bank_number', 'map_bank_with_kdp_of_lieu')

    def sync_bank_on_ggsheet(self, request, queryset):
        sync_receive_bank_on_ggsheet.delay()

    def sync_total_accounts_per_bank_number(self, request, queryset):
        if settings.DEBUG:
            sync_total_accounts_per_bank_number()
        else:
            sync_total_accounts_per_bank_number.delay()

    def map_bank_with_kdp_of_lieu(self, request, queryset):
        if settings.DEBUG:
            map_bank_with_kdp_account_on_ggsheet()
        else:
            map_bank_with_kdp_account_on_ggsheet.delay()


@admin.register(TransactionUpload)
class TransactionUploadAdmin(admin.ModelAdmin):
    list_display = ["id", "upload_name", "upload_file", "service", "status", "note", "created_at"]
    search_fields = ("upload_name", "service__email", "note")
    list_filter = ("service__provider",)
    actions = ('analyze_upload', )

    def analyze_upload(self, request, queryset):
        if settings.DEBUG:
            read_transaction_csv()
        else:
            read_transaction_csv.delay()


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['id', 'code', 'description', 'amount', 'currency', 'service', 'received_at', 'status', 'type']
    search_fields = ("description", "code", "service__email")
    list_filter = ("service__provider", "type", "status")
    actions = ("find_kdp_payment", )

    def find_kdp_payment(self, request, queryset):
        if settings.DEBUG:
            find_kdp_payment()
        else:
            find_kdp_payment.delay()
