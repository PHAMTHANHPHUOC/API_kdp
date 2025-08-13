from django.contrib import admin
from .models import KDPAccount, KDPDownloadSale, KDPPayment, KDPDownloadSaleLog, KDPTag, \
    KDPAccountHistory, KDPCurrency, KDPEmail, KDPTeam, KDPPaymentHistory, KDPCriteriaTag, KDPCache, KDPProductTag, \
    KDPEmailForward, KDPProductPublish, KDPDownloadProductPublish, KDPProductPublishHistory, KDPBookType, KDPNiche, \
    KDPSale
from .tasks.currencies import update_currencies_rate
from .tasks.dashboard import test_hard_worker, test_default_worker
from .tasks.calculate import check_bank_ending, check_amazon_id_exists, check_date_sale_account, find_transaction, \
    scan_product_tag
from .tasks.email import read_kdp_email
from .tasks.account import kdp_scan_finance_bank, account_status_activity
from django.conf import settings

from .tasks.kdp_download_sale import read_json_sale
from .tasks.report_kdp import payment, sale_refund_royalty, market, product_type, account, best_selling, top_product, \
    sale_all_team, general_status_unitsold, book_type
from .tasks.product_publish import remove_duplicate_product_publish, read_json_product
from .tasks.report_kdp.product_tags import chart_product_tags
from .tasks.report_publishing import publishing, product_type as product_type_publishing
from .tasks.report_personal import report


@admin.register(KDPAccount)
class KDPAccountAdmin(admin.ModelAdmin):
    list_display = ["username", "password", "google_2fa", "download_sale_version", "bank_number", "user", "status"]
    search_fields = ["username", "bank_number"]
    list_filter = ["status", "download_sale_version"]
    actions = ("test_default_worker", "test_hard_worker", "check_date_sale_account", "scan_finance_bank",
               "account_status_activity",)

    def test_default_worker(self, request, queryset):
        test_default_worker.delay()

    def test_hard_worker(self, request, queryset):
        test_hard_worker.delay()

    def check_date_sale_account(self, request, queryset):
        check_date_sale_account.delay()

    def scan_finance_bank(self, request, queryset):
        if settings.DEBUG:
            kdp_scan_finance_bank()
        else:
            kdp_scan_finance_bank.delay()

    def account_status_activity(self, request, queryset):
        if settings.DEBUG:
            account_status_activity()
        else:
            account_status_activity.delay()


@admin.register(KDPDownloadSale)
class KDPSaleReportAdmin(admin.ModelAdmin):
    list_display = ["kdp_account", "sale_csv", "payment_csv", "download_sale_version", "status", "created_at", ]
    search_fields = ("status", "kdp_account__username")
    actions = ('set_status_pending', 'check_amazon_id_exists', 'check_bank_ending', 'replace_bank_number')

    def set_status_pending(self, request, queryset):
        for obj_sale in queryset:
            obj_sale.status = "pending"
            obj_sale.save()

    def check_amazon_id_exists(self, request, queryset):
        check_amazon_id_exists.delay()

    def check_bank_ending(self, request, queryset):
        check_bank_ending.delay()


@admin.register(KDPSale)
class KDPSaleAdmin(admin.ModelAdmin):
    list_display = ["order_number", "kdp_account", "kdp_product_publish", "units_sold", "transaction_type", "marketplace",
                    "ordered_at", ]
    search_fields = ('kdp_account__username',)


@admin.register(KDPPayment)
class KDPPaymentAdmin(admin.ModelAdmin):
    list_display = ["kdp_account", "payment_number", "marketplace", "payment_date", "method", "currency",
                    "accrued_royalty", "payout_amount", "currency_rate"]
    search_fields = ("kdp_account__username",)
    list_filter = ("finance_status",)
    actions = ("find_transaction")

    def find_transaction(self, request, queryset):
        if settings.DEBUG:
            find_transaction()
        else:
            find_transaction.delay()


@admin.register(KDPDownloadSaleLog)
class KDPDownloadSaleLogAdmin(admin.ModelAdmin):
    list_display = ["kdp_account", "log", "created_at"]
    ordering = ("-created_at",)
    search_fields = ["kdp_account__username", "log"]
    actions = ("set_download_version1", "analyze_json_sale")

    def set_download_version1(self, request, queryset):
        for obj_log in queryset:
            obj_account = obj_log.kdp_account
            obj_account.download_sale_version = 1
            obj_account.save()

    def analyze_json_sale(self, request, queryset):
        if settings.DEBUG:
            read_json_sale()
        else:
            read_json_sale.delay()


@admin.register(KDPTag)
class KDPTagAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]


@admin.register(KDPCriteriaTag)
class KDPCriteriaTagAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]


@admin.register(KDPAccountHistory)
class KDPAccountHistoryAdmin(admin.ModelAdmin):
    list_display = ["action", "edited_by", "account_kdp", "type", "value_old", "value_new"]


@admin.register(KDPCurrency)
class KDPCurrenciesAdmin(admin.ModelAdmin):
    list_display = ["name", "currency", "rate", "symbol"]
    actions = ("update_currencies",)
    search_fields = ["name", "currency"]

    def update_currencies(self, request, queryset):
        if settings.DEBUG:
            update_currencies_rate()
        else:
            update_currencies_rate.delay()


@admin.register(KDPEmail)
class KDPEmailAdmin(admin.ModelAdmin):
    list_display = ["date", "name", "kdp_account", "title", "status", "seen"]
    ordering = ("-date",)
    search_fields = ["kdp_account__username", "status"]


@admin.register(KDPTeam)
class KDPTeamAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "leader"]
    filter_horizontal = ["assigned_users"]


@admin.register(KDPPaymentHistory)
class KDPPaymentHistoryAdmin(admin.ModelAdmin):
    list_display = ["action", "edited_by", "account_kdp", "payment_number", "type", "value_old", "value_new"]


@admin.register(KDPCache)
class KDPCacheAdmin(admin.ModelAdmin):
    list_display = ["name", "updated"]
    actions = ("chart_payment_v2", "chart_sale_refund_royalty_v2", "chart_market_v2",
               "chart_product_type_v2", "chart_account_status_v2", "chart_table_best_selling_v2", "chart_table_top_product_v2",
               "sale_all_team_v2", "report_publishing", "product_type_publishing", "table_top_member",
               "chart_general_status_unitsold", "chart_used_date", "chart_status_account", "chart_product_tags",
               "chart_book_type",)

    def chart_status_account(self, request, queryset):
        if settings.DEBUG:
            account.chart_status_account()
        else:
            account.chart_status_account.delay()

    def chart_used_date(self, request, queryset):
        if settings.DEBUG:
            account.chart_used_date()
        else:
            account.chart_used_date.delay()

    def chart_payment_v2(self, request, queryset):
        if settings.DEBUG:
            payment.chart_payment()
        else:
            payment.chart_payment.delay()

    def chart_sale_refund_royalty_v2(self, request, queryset):
        if settings.DEBUG:
            sale_refund_royalty.chart_sale_refund_royalty()
        else:
            sale_refund_royalty.chart_sale_refund_royalty.delay()

    def chart_market_v2(self, request, queryset):
        if settings.DEBUG:
            market.chart_market()
        else:
            market.chart_market.delay()

    def chart_product_type_v2(self, request, queryset):
        if settings.DEBUG:
            product_type.chart_product_type()
        else:
            product_type.chart_product_type.delay()

    def chart_account_status_v2(self, request, queryset):
        if settings.DEBUG:
            account.chart_account_status()
        else:
            account.chart_account_status.delay()

    def chart_table_best_selling_v2(self, request, queryset):
        if settings.DEBUG:
            best_selling.table_best_selling()
        else:
            best_selling.table_best_selling.delay()

    def chart_table_top_product_v2(self, request, queryset):
        if settings.DEBUG:
            top_product.table_top_product()
        else:
            top_product.table_top_product.delay()

    def sale_all_team_v2(self, request, queryset):
        if settings.DEBUG:
            sale_all_team.chart_sale_all_team()
        else:
            sale_all_team.chart_sale_all_team.delay()

    def report_publishing(self, request, queryset):
        if settings.DEBUG:
            publishing.chart_publishing()
        else:
            publishing.chart_publishing.delay()

    def product_type_publishing(self, request, queryset):
        if settings.DEBUG:
            product_type_publishing.chart_product_type_publishing()
        else:
            product_type_publishing.chart_product_type_publishing.delay()

    def table_top_member(self, request, queryset):
        if settings.DEBUG:
            report.table_report_personal()
        else:
            report.table_report_personal.delay()

    def chart_general_status_unitsold(self, request, queryset):
        if settings.DEBUG:
            general_status_unitsold.chart_general_status_unitsold()
        else:
            general_status_unitsold.chart_general_status_unitsold.delay()

    def chart_product_tags(self, request, queryset):
        if settings.DEBUG:
            chart_product_tags()
        else:
            chart_product_tags.delay()

    def chart_book_type(self, request, queryset):
        if settings.DEBUG:
            book_type.chart_book_type()
        else:
            book_type.chart_book_type.delay()


@admin.register(KDPProductTag)
class KDPProductTagAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "description"]
    actions = ("scan_product_tag",)

    def scan_product_tag(self, request, queryset):
        if settings.DEBUG:
            scan_product_tag()
        else:
            scan_product_tag.delay()


@admin.register(KDPEmailForward)
class KDPEmailForwardAdmin(admin.ModelAdmin):
    list_display = ["team", "username", "password"]
    actions = ("read_kdp_email",)

    def read_kdp_email(self, request, queryset):
        if settings.DEBUG:
            read_kdp_email()
        else:
            read_kdp_email.delay()


@admin.register(KDPProductPublish)
class KDPProductPublishAdmin(admin.ModelAdmin):
    list_display = ["amazon_product_id", "asin", "title", "image_url", "isbn", "status", "last_edit_date", "release_date", "kdp_account"]
    search_fields = ('kdp_account__username',)
    actions = ("remove_duplicate_product_publish", "analyze_json_product")

    def remove_duplicate_product_publish(self, request, queryset):
        if settings.DEBUG:
            remove_duplicate_product_publish()
        else:
            remove_duplicate_product_publish.delay()

    def analyze_json_product(self, request, queryset):
        if settings.DEBUG:
            read_json_product()
        else:
            read_json_product.delay()


@admin.register(KDPDownloadProductPublish)
class KDPDownloadProductPublishAdmin(admin.ModelAdmin):
    list_display = ["kdp_account", "publish_csv_name", "publish_csv", "status"]
    actions = ("read_json_product",)
    search_fields = ["kdp_account__username"]

    def read_json_product(self, request, queryset):
        if settings.DEBUG:
            read_json_product()
        else:
            read_json_product.delay()


@admin.register(KDPProductPublishHistory)
class KDPProductPublishHistoryAdmin(admin.ModelAdmin):
    list_display = ["kdp_product_publish", "value_old", "value_new", "type"]


@admin.register(KDPBookType)
class KDPBookTypeAdmin(admin.ModelAdmin):
    list_display = ["type", "sub_type", "code"]
    search_fields = ["type", "sub_type", "code"]


@admin.register(KDPNiche)
class KDPNicheAdmin(admin.ModelAdmin):
    list_display = ["niche", "sub_niche", "code"]
    search_fields = ["niche", "sub_niche", "code"]
