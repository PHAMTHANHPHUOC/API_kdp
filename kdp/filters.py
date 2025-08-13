import operator
from datetime import date, datetime, timedelta
from decimal import Decimal
from functools import reduce

import arrow
import django_filters
from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.utils import timezone
from django_filters import DateTimeFromToRangeFilter, FilterSet
from django_filters.widgets import RangeWidget

from finance.models import FINANCE_PROVIDERS
from resources.models import MailService, ProxyService
from .models import (
    KDPAccount, KDPAccountHistory, KDPBookType, KDPCustomerCare, KDPDownloadProductPublish,
    KDPDownloadSale, KDPDownloadSaleLog, KDPEmail, KDPEmailForward, KDPNiche,
    KDPPayment, KDPPaymentHistory, KDPProduct, KDPProductPublish, KDPProductPublishHistory,
    KDPProductTag, KDPSale, KDPTag, KDPTeam, TRADEMARK_LEVEL
)

User = get_user_model()

FILTER_PASS_CHOICES = (
    ('changed password', "Changed Password"),
    ('not changed password', "NOT Changed Password")
)

FILTER_DOWNLOAD_CHOICES = (
    ('downloaded', "Downloaded sale"),
    ('not downloaded', "NOT Downloaded sale")
)

FILTER_TEAM = [
    ('none', "No team"),
]

FILTER_HAS_BANK = [
    ('has_bank', 'Has Bank'),
    ('no_bank', 'No Bank')
]
FILTER_HAS_AMAZON = [
    ('has_amazon', 'Has Amazon'),
    ('no_amazon', 'No Amazon')
]
FILTER_HAS_ASIN = [
    ('has_asin', 'Has Asin'),
    ('no_asin', 'No Asin'),
]

FILTER_HAS_BOD = [
    ('has_bod', 'Has DoB'),
    ('no_bod', 'No DoB'),
]

FILTER_ROLES = (
    ("leader", "Leader"),
    ("member", "Member"),
    ("rnd", "RnD"),
    ("publisher", "Publisher"),
    ("designer", "Designer"),
    ("indexer", "Indexer"),
)

FILTER_FINANCE_STATUS = (
    ('pending', 'Pending'),
    ('failed', 'Failed'),
    ('no status', 'No Status'),
)

FILTER_EMAIL_TYPE = (
    ("hotmail", "Hotmail"),
    ("gmail", "Gmail"),
)

FILTER_HAS_PUBLISH_DATE = (
    ('has_publish_date', 'Has Publish Date'),
    ('no_publish_date', 'No Publish Date'),
)

FILTER_PRODUCT_HAS_TOTAL_UNITS_SOLD = (
    ('has_total_units_sold', 'Has Total Units Sold'),
    ('no_total_units_sold', 'No Total Units Sold'),
)

FILTER_HAS_PRODUCTS = (
    ('has_products', 'Has Products'),
    ('has_no_products', 'Has No Products'),
)

FILTER_HAS_NEWMOON_INBOX_EMAIL = (
    ("has_newmoon_inbox_email", "Has Newmoon Inbox Email"),
    ("has_no_newmoon_inbox_email", "Has No Newmoon Inbox Email"),
)

FILTER_ACCOUNT_HAS_TOTAL_UNITS_SOLD = (
    ('all_time', 'All Time'), 
    ('3_months', 'Last 3 Months'),
    ('6_months', 'Last 6 Months'),
    ('12_months', 'Last 12 Months'),
)

FILTER_HAS_NO_DOWNLOAD_SALE_MORE_THAN_3_DAYS = (
    ("yes", "Yes"),
    ("no", "No"),
)

FILTER_HAS_PROXY_IN_SYSTEM = (
    ("yes", "Yes"),
    ("no", "No"),
)

def get_teams():
    _TEMP = FILTER_TEAM.copy()
    try:
        KDPTeam.objects.all().values('name')
        for item in KDPTeam.objects.all():
            _TEMP.append((item.name, item.name))
    except:
        pass
    return _TEMP


def get_marketplace():
    _TEMP = [("none", "None")]
    try:
        for item in KDPSale.objects.values("marketplace").distinct().order_by("marketplace"):
            if item["marketplace"] is not None:
                _TEMP.append((item["marketplace"], item["marketplace"]))
    except:
        pass
    return _TEMP


def get_mail_status():
    _TEMP = [('none', 'None')]
    try:
        for item in MailService.objects.values('status').distinct().order_by("status"):
            if item['status'] is not None:
                _TEMP.append((item['status'], item['status'].capitalize()))
    except:
        pass
    return _TEMP


FILTER_STATUS_EMAIL = [
    ('none', 'no status')
]


def get_type_products():
    _TEMP = [('none', 'no type')]
    try:
        for item in KDPProduct.objects.values('type').distinct().order_by("type"):
            if item['type'] is not None:
                _TEMP.append((item['type'], item['type']))
    except:
        pass
    return _TEMP


def get_status_email():
    _TEMP = FILTER_STATUS_EMAIL.copy()
    try:
        for item in KDPEmail.objects.order_by().values('status').distinct():
            if item['status'] is not None:
                _TEMP.append((item['status'], item['status']))
    except:
        pass
    return _TEMP


def get_book_types():
    _TEMP = [('none', 'None')]
    try:
        for item in KDPBookType.objects.values('id', 'code').distinct().order_by("code"):
            if item['code'] is not None:
                _TEMP.append((item['id'], item['code']))
    except:
        pass
    return _TEMP


def get_niches():
    _TEMP = [('none', 'None')]
    try:
        for item in KDPNiche.objects.values('id', 'niche').distinct().order_by("niche"):
            if item['name'] is not None:
                _TEMP.append((item['id'], item['niche']))
    except:
        pass
    return _TEMP


class AgeRangeWidget(RangeWidget):
    def __init__(self, attrs=None):
        input_attrs = {
            "style": "width: 70px; padding: 5px;",
            "class": "form-control input-sm",
        }
        widgets = (
            forms.NumberInput(attrs={**input_attrs, "placeholder": "Min"}),
            forms.NumberInput(attrs={**input_attrs, "placeholder": "Max"}),
        )
        super().__init__(attrs=attrs)
        self.widgets = widgets


class KDPAccountFilter(FilterSet):
    username = django_filters.CharFilter(field_name="username", lookup_expr="icontains", label="Username")
    bank_number = django_filters.CharFilter(field_name="bank_number", lookup_expr="iendswith", label="Bank Number")
    note = django_filters.CharFilter(field_name="note", lookup_expr="icontains", label="Note")
    assign = django_filters.CharFilter(field_name="user", label="Assigned user", method="filter_assign")
    total_order = django_filters.RangeFilter()
    tags = django_filters.CharFilter(field_name="tags", label="Tags", method="filter_tags")
    list_username = django_filters.CharFilter(label="List Username", method="filter_list_username")
    units_payment_paid = django_filters.RangeFilter(label="Unit Paid")
    units_payment_pending = django_filters.RangeFilter(label="Unit Pending")
    units_payment_failed = django_filters.RangeFilter(label="Unit Failed")
    team = django_filters.ChoiceFilter(choices=get_teams(), label="Team", method="filter_team")
    criteria_tags = django_filters.CharFilter(field_name="criteria_tags", label="Criteria Tags",
                                              method="filter_criteria_tags")
    full_name = django_filters.CharFilter(field_name="full_name", lookup_expr="icontains", label="Full name")
    daily_date = DateTimeFromToRangeFilter(field_name="daily_date", label="Daily Date", method="filter_daily_date")
    date_die = DateTimeFromToRangeFilter(field_name="date_die", label="Date Die", method="filter_date_die")
    last_date_order = django_filters.NumberFilter(label="Last Date Order", method="filter_last_date_order")
    finance_status = django_filters.ChoiceFilter(choices=FILTER_FINANCE_STATUS, label="Finance Status",
                                                 method="filter_finance_status")
    list_id_of_id = django_filters.CharFilter(label="List ID", method="filter_list_id_of_id")
    list_firebase_id = django_filters.CharFilter(label="List Firebase ID", method="filter_list_firebase_id")
    list_amazon_id = django_filters.CharFilter(label="List Amazon ID", method="filter_list_amazon_id")
    list_status = django_filters.CharFilter(label="List Status", method="filter_list_status")
    has_products = django_filters.ChoiceFilter(choices=FILTER_HAS_PRODUCTS, method="filter_has_products", label="Has Products")
    age = django_filters.RangeFilter(
        field_name="created_at",
        method="filter_age",
        label="Age (Months)",
        widget=AgeRangeWidget(),
    )
    country = django_filters.CharFilter(
        field_name="country", lookup_expr="icontains", label="Country"
    )
    state = django_filters.CharFilter(
        field_name="state", lookup_expr="icontains", label="State"
    )
    has_total_units_sold = django_filters.ChoiceFilter(
        choices=FILTER_ACCOUNT_HAS_TOTAL_UNITS_SOLD,
        method="filter_has_total_units_sold",
        label="Has Total Units Sold",
    )
    has_newmoon_inbox_email = django_filters.ChoiceFilter(
        choices=FILTER_HAS_NEWMOON_INBOX_EMAIL,
        method="filter_has_newmoon_inbox_email",
        label="Has Newmoon Inbox Email",
    )
    mail_status = django_filters.ChoiceFilter(field_name="mailservice__status", choices=get_mail_status(), label="Mail Status")
    mail_scan_status = django_filters.CharFilter(field_name="mailservice__scan_status", lookup_expr="icontains", label="Mail Scan Status")

    class Meta:
        model = KDPAccount
        fields = (
            "id",
            "username",
            "bank_number",
            "assign",
            "status",
            "note",
            "total_order",
            "note",
            "tags",
            "criteria_tags",
            "units_payment_paid",
            "units_payment_pending",
            "units_payment_failed",
            "team",
            "amazon_id",
            "full_name",
            "daily_date",
            "date_die",
            "last_date_order",
            "finance_status",
            "age",
            "country",
            "state",
            "mail_status",
            "mail_scan_status",
            "has_products",
            "has_total_units_sold",
            "has_newmoon_inbox_email",
            "list_status",
            "list_id_of_id",
            "list_username",
            "list_amazon_id",
            "list_firebase_id",
        )

    def filter_list_status(self, queryset, name, value):
        list_status = value.strip(",").split(",")
        return queryset.filter(status__in=list_status)

    def filter_assign(self, queryset, name, value):
        return queryset.filter(assigned_users__username=value)

    def filter_tags(self, queryset, name, value):
        list_tags = value.strip(",").split(',')
        for name in list_tags:
            queryset = queryset.filter(tags__name=name)
        return queryset

    def filter_criteria_tags(self, queryset, name, value):
        list_criteria_tags = value.strip(",").split(',')
        for name in list_criteria_tags:
            queryset = queryset.filter(criteria_tags__name=name)
        return queryset

    def filter_list_username(self, queryset, name, value):
        list_username = value.strip().split(',')
        return queryset.filter(Q(username__in=list_username))

    def filter_team(self, queryset, value, name):
        if name == 'none':
            return queryset.filter(team__isnull=True)
        else:
            return queryset.filter(team__name=name)

    def filter_daily_date(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(daily_date__range=(start, stop))

    def filter_last_date_order(self, queryset, name, value):
        range_date = (date.today() - timedelta(days=int(value))).isoformat()
        return queryset.filter(last_date_order__gt=range_date)

    def filter_finance_status(self, queryset, name, value):
        if value == 'no status':
            return queryset.filter(Q(finance_status__isnull=True) | Q(finance_status=''))
        else:
            return queryset.filter(finance_status__icontains=value)

    def filter_list_firebase_id(self, queryset, name, value):
        list_firebase_id = value.strip().split(',')
        return queryset.filter(Q(browser__firebase_id__in=list_firebase_id))

    def filter_list_id_of_id(self, queryset, name, value):
        list_id_of_id = value.strip().split(',')
        res = []
        for i in list_id_of_id:
            if i:
                res.append(i)
        return queryset.filter(Q(id__in=res))

    def filter_list_amazon_id(self, queryset, name, value):
        list_amazon_id = value.strip().split(',')
        return queryset.filter(Q(amazon_id__in=list_amazon_id))

    def filter_date_die(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(date_die__range=(start, stop))

    def filter_has_products(self, queryset, value, name):
        if name == 'has_no_products':
            return queryset.annotate(num_product_publish=Count('kdpproductpublish')).filter(num_product_publish=0)
        elif name == 'has_products':
            return queryset.annotate(num_product_publish=Count('kdpproductpublish')).filter(num_product_publish__gt=0)
        else:
            return queryset

    def filter_age(self, queryset, name, value):
        now = datetime.now()

        if value.start is not None:
            start_date = now - timedelta(
                days=int(Decimal(value.start) * 30)
            )  # Convert to int and approximate month to 30 days
        else:
            start_date = None

        if value.stop is not None:
            end_date = now - timedelta(
                days=int(Decimal(value.stop) * 30)
            )  # Convert to int and approximate month to 30 days
        else:
            end_date = None

        if start_date and end_date:
            return queryset.filter(created_at__range=(end_date, start_date))
        elif start_date:
            return queryset.filter(created_at__lte=start_date)
        elif end_date:
            return queryset.filter(created_at__gte=end_date)
        else:
            return queryset

    def filter_has_total_units_sold(self, queryset, name, value):
        if value == "all_time":
            return queryset.filter(total_units_sold_all_time__gt=0)
        elif value == "3_months":
            return queryset.filter(total_units_sold_3m__gt=0)
        elif value == "6_months":
            return queryset.filter(total_units_sold_6m__gt=0)
        elif value == "12_months":
            return queryset.filter(total_units_sold_12m__gt=0)
        return queryset

    def filter_has_newmoon_inbox_email(self, queryset, name, value):
        if value == "has_newmoon_inbox_email":
            return queryset.filter(mailservice__isnull=False)
        elif value == "has_no_newmoon_inbox_email":
            return queryset.filter(mailservice__isnull=True)
        return queryset


class KDPManageAccountFilter(FilterSet):
    # username = django_filters.CharFilter(field_name="username", lookup_expr="icontains", label="User name")
    bank_number = django_filters.CharFilter(field_name="bank_number", lookup_expr="iendswith", label="Bank Number")
    note = django_filters.CharFilter(field_name="note", lookup_expr="icontains", label="Note")
    assign = django_filters.CharFilter(field_name="user", label="Assigned user", method="filter_assign")
    total_order = django_filters.RangeFilter()
    tags = django_filters.CharFilter(field_name="tags", label="Tags", method="filter_tags")
    download_sale_version = django_filters.CharFilter(field_name="download_sale_version", label="Sale version")
    auto_version = django_filters.CharFilter(field_name="auto_version", label="Auto version")
    changed_pass = django_filters.ChoiceFilter(choices=FILTER_PASS_CHOICES, method="filter_changed_pass",
                                               label="Password")
    downloaded_sale = django_filters.ChoiceFilter(choices=FILTER_DOWNLOAD_CHOICES, method="filter_downloaded_sale",
                                                  label="Downloaded Sale")
    list_username = django_filters.CharFilter(label="List Username", method="filter_list_username")
    list_firebase_id = django_filters.CharFilter(label="List Firebase ID", method="filter_list_firebase_id")
    units_payment_paid = django_filters.RangeFilter(label="Unit Paid")
    units_payment_pending = django_filters.RangeFilter(label="Unit Pending")
    units_payment_failed = django_filters.RangeFilter(label="Unit Failed")
    team = django_filters.ChoiceFilter(choices=get_teams(), label="Team", method="filter_team")
    criteria_tags = django_filters.CharFilter(field_name="criteria_tags", label="Criteria Tags",
                                              method="filter_criteria_tags")
    full_name = django_filters.CharFilter(field_name="full_name", lookup_expr="icontains", label="Legal name")
    # proxy_ip = django_filters.CharFilter(field_name="browser__proxy_ip", lookup_expr="icontains", label="Proxy Ip")
    proxy_port = django_filters.CharFilter(field_name="browser__proxy_port", lookup_expr="icontains",
                                           label="Proxy Port")
    has_bank = django_filters.ChoiceFilter(choices=FILTER_HAS_BANK, method="filter_has_bank", label="Has Bank")
    has_bank_ending = django_filters.ChoiceFilter(choices=FILTER_HAS_BANK, method="filter_has_bank_ending",
                                                  label="Has BankEnding")
    list_banknum = django_filters.CharFilter(label="List BankNum", method="filter_list_banknum")
    list_ip = django_filters.CharFilter(label="List Proxy IP", method="filter_list_ip")
    list_amazon_id = django_filters.CharFilter(label="List Amazon ID", method="filter_list_amazon_id")
    service_email = django_filters.CharFilter(field_name="finance_bank__service__email", lookup_expr="icontains",
                                              label="Service Finance Email")
    daily_date = DateTimeFromToRangeFilter(field_name="daily_date", label="Daily Date", method="filter_daily_date")
    list_id = django_filters.CharFilter(label="List ID", method="filter_list_id")
    date_die = DateTimeFromToRangeFilter(field_name="date_die", label="Date Die", method="filter_date_die")
    list_status = django_filters.CharFilter(label="List Status", method="filter_list_status")
    has_amazon = django_filters.ChoiceFilter(choices=FILTER_HAS_AMAZON, method="filter_has_amazon", label="Has Amazon")
    list_teams = django_filters.CharFilter(label="List Teams", method="filter_list_teams")
    has_bod = django_filters.ChoiceFilter(choices=FILTER_HAS_BOD, method="filter_has_bod", label="Has DoB")
    has_products = django_filters.ChoiceFilter(choices=FILTER_HAS_PRODUCTS, method="filter_has_products", label="Has Products")
    age = django_filters.RangeFilter(
        field_name="created_at",
        method="filter_age",
        label="Age (Months)",
        widget=AgeRangeWidget(),
    )
    country = django_filters.CharFilter(
        field_name="country", lookup_expr="icontains", label="Country"
    )
    state = django_filters.CharFilter(
        field_name="state", lookup_expr="icontains", label="State"
    )
    has_total_units_sold = django_filters.ChoiceFilter(
        choices=FILTER_ACCOUNT_HAS_TOTAL_UNITS_SOLD,
        method="filter_has_total_units_sold",
        label="Has Total Units Sold",
    )
    has_newmoon_inbox_email = django_filters.ChoiceFilter(
        choices=FILTER_HAS_NEWMOON_INBOX_EMAIL,
        method="filter_has_newmoon_inbox_email",
        label="Has Newmoon Inbox Email",
    )
    has_no_download_sale_more_than_3_days = django_filters.ChoiceFilter(
        choices=FILTER_HAS_NO_DOWNLOAD_SALE_MORE_THAN_3_DAYS,
        method="filter_has_no_download_sale_more_than_3_days",
        label="Has No Download Sale More Than 3 Days",
    )
    mail_status = django_filters.ChoiceFilter(field_name="mailservice__status", choices=get_mail_status(), label="Mail Status")
    mail_scan_status = django_filters.CharFilter(field_name="mailservice__scan_status", lookup_expr="icontains", label="Mail Scan Status")
    email_type = django_filters.ChoiceFilter(
        choices=FILTER_EMAIL_TYPE, method="filter_email_type", label="Email Type"
    )
    has_proxy_in_system = django_filters.ChoiceFilter(choices=FILTER_HAS_PROXY_IN_SYSTEM, method="filter_has_proxy_in_system", label="Has Proxy in System")

    class Meta:
        model = KDPAccount
        fields = (
            "tags",
            "assign",
            "status",
            "note",
            "team",
            "auto_version",
            "download_sale_version",
            "total_order",
            "note",
            "changed_pass",
            "downloaded_sale",
            "id",
            "criteria_tags",
            "units_payment_paid",
            "units_payment_pending",
            "units_payment_failed",
            "full_name",
            "proxy_port",
            "bank_number",
            "service_email",
            "finance_bank__service__provider",
            "daily_date",
            "date_die",
            "age",
            "country",
            "state",
            "mail_status",
            "mail_scan_status",
            "has_amazon",
            "has_bank",
            "has_bank_ending",
            "has_bod",
            "has_products",
            "has_total_units_sold",
            "has_newmoon_inbox_email",
            "has_no_download_sale_more_than_3_days",
            "has_proxy_in_system",
            "email_type",
            "list_id",
            "list_username",
            "list_banknum",
            "list_firebase_id",
            "list_amazon_id",
            "list_ip",
            "list_status",
            "list_teams",
        )

    def filter_list_teams(self, queryset, name, value):
        list_teams = value.strip(",").split(",")
        obj_team = KDPTeam.objects.filter(name__in=list_teams)
        return queryset.filter(team__in=obj_team)

    def filter_has_amazon(self, queryset, value, name):
        if name == 'no_amazon':
            return queryset.filter(Q(amazon_id__isnull=True) | Q(amazon_id=''))
        else:
            return queryset.filter(amazon_id__isnull=False).exclude(amazon_id='')

    def filter_list_status(self, queryset, name, value):
        list_status = value.strip(",").split(",")
        return queryset.filter(status__in=list_status)

    def filter_assign(self, queryset, name, value):
        return queryset.filter(assigned_users__username=value)

    def filter_tags(self, queryset, name, value):
        list_tags = value.strip(",").split(',')
        is_check = list_tags.pop()
        if is_check == 'true':
            return queryset.filter(reduce(operator.or_, (Q(tags__name=x) for x in list_tags))).distinct()
        else:
            for name in list_tags:
                queryset = queryset.filter(tags__name=name)
            return queryset

    def filter_criteria_tags(self, queryset, name, value):
        list_criteria_tags = value.strip(",").split(',')
        for name in list_criteria_tags:
            queryset = queryset.filter(criteria_tags__name=name)
        return queryset

    def filter_changed_pass(self, queryset, name, value):
        if value == "changed password":
            obj_tags = KDPTag.objects.filter(name="changed password")
            return queryset.filter(tags__in=obj_tags)
        elif value == "not changed password":
            obj_tags = KDPTag.objects.filter(name="changed password")
            return queryset.exclude(tags__in=obj_tags)

    def filter_downloaded_sale(self, queryset, name, value):
        if value == "downloaded":
            return queryset.exclude(download_sale_at__isnull=True)
        elif value == "not downloaded":
            return queryset.filter(download_sale_at__isnull=True)

    def filter_list_username(self, queryset, name, value):
        list_username = value.strip().split(',')
        return queryset.filter(username__in=list_username)

    def filter_list_firebase_id(self, queryset, name, value):
        list_firebase_id = value.strip().split(',')
        return queryset.filter(browser__firebase_id__in=list_firebase_id)

    def filter_team(self, queryset, value, name):
        if name == 'none':
            return queryset.filter(team__isnull=True)
        else:
            return queryset.filter(team__name=name)

    def filter_has_bank(self, queryset, value, name):
        if name == 'no_bank':
            return queryset.filter(Q(bank_number__isnull=True) | Q(bank_number=''))
        else:
            return queryset.filter(bank_number__isnull=False).exclude(bank_number='')

    def filter_has_bod(self, queryset, value, name):
        if name == 'no_bod':
            return queryset.filter(bod=None)
        else:
            return queryset.exclude(bod=None)

    def filter_has_products(self, queryset, value, name):
        if name == 'has_no_products':
            return queryset.annotate(num_product_publish=Count('kdpproductpublish')).filter(num_product_publish=0)
        elif name == 'has_products':
            return queryset.annotate(num_product_publish=Count('kdpproductpublish')).filter(num_product_publish__gt=0)
        else:
            return queryset

    def filter_has_bank_ending(self, queryset, value, name):
        if name == 'no_bank':
            return queryset.filter(Q(bank_ending__isnull=True) | Q(bank_ending=''))
        else:
            return queryset.exclude(bank_ending='').filter(bank_ending__isnull=False)

    def filter_list_banknum(self, queryset, name, value):
        list_bank = value.strip().split(',')
        return queryset.filter(bank_number__in=list_bank)

    def filter_list_ip(self, queryset, name, value):
        list_ip = value.strip().split(',')
        return queryset.filter(browser__proxy_ip__in=list_ip)

    def filter_list_amazon_id(self, queryset, name, value):
        list_amazon_id = value.strip().split(',')
        return queryset.filter(amazon_id__in=list_amazon_id)

    def filter_daily_date(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(daily_date__range=(start, stop))

    def filter_list_id(self, queryset, name, value):
        list_id = value.strip().split(',')
        res = []
        for i in list_id:
            if i:
                res.append(i)
        return queryset.filter(id__in=res)

    def filter_date_die(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(date_die__range=(start, stop))

    def filter_age(self, queryset, name, value):
        now = datetime.now()

        if value.start is not None:
            start_date = now - timedelta(
                days=int(Decimal(value.start) * 30)
            )  # Convert to int and approximate month to 30 days
        else:
            start_date = None

        if value.stop is not None:
            end_date = now - timedelta(
                days=int(Decimal(value.stop) * 30)
            )  # Convert to int and approximate month to 30 days
        else:
            end_date = None

        if start_date and end_date:
            return queryset.filter(created_at__range=(end_date, start_date))
        elif start_date:
            return queryset.filter(created_at__lte=start_date)
        elif end_date:
            return queryset.filter(created_at__gte=end_date)
        else:
            return queryset

    def filter_has_total_units_sold(self, queryset, name, value):
        if value == "all_time":
            return queryset.filter(total_units_sold_all_time__gt=0)
        elif value == "3_months":
            return queryset.filter(total_units_sold_3m__gt=0)
        elif value == "6_months":
            return queryset.filter(total_units_sold_6m__gt=0)
        elif value == "12_months":
            return queryset.filter(total_units_sold_12m__gt=0)
        return queryset

    def filter_has_newmoon_inbox_email(self, queryset, name, value):
        if value == "has_newmoon_inbox_email":
            return queryset.filter(mailservice__isnull=False)
        elif value == "has_no_newmoon_inbox_email":
            return queryset.filter(mailservice__isnull=True)
        return queryset

    def filter_has_no_download_sale_more_than_3_days(self, queryset, name, value):
        three_days_ago = timezone.now() - timedelta(days=3)

        if value == "yes":
            return queryset.filter(latest_download_sale_date__lt=three_days_ago)
        elif value == "no":
            return queryset.filter(latest_download_sale_date__gte=three_days_ago)

        return queryset

    def filter_email_type(self, queryset, name, value):
        if value == 'hotmail':
            return queryset.filter(username__icontains='@hotmail')
        elif value == 'gmail':
            return queryset.filter(username__icontains='@gmail')
        return queryset
    
    def filter_has_proxy_in_system(self, queryset, name, value):
        # Create base query for accounts with browser proxy info
        has_proxy_info = Q(
            browser__isnull=False,
            browser__proxy_ip__isnull=False,
            browser__proxy_port__isnull=False
        ) & ~Q(browser__proxy_ip='') & ~Q(browser__proxy_port='')

        # Get existing proxy combinations from ProxyService using values() to optimize query
        proxy_combinations = ProxyService.objects.exclude(
            Q(ip__isnull=True) | Q(port__isnull=True) | Q(ip='') | Q(port='')
        ).values('ip', 'port')

        # Build a query for matching proxy combinations
        proxy_query = reduce(operator.or_, [
            Q(browser__proxy_ip=proxy['ip'], browser__proxy_port=proxy['port'])
            for proxy in proxy_combinations
        ], Q())

        if value == "yes":
            # Return accounts where browser proxy matches ProxyService entries
            return queryset.filter(has_proxy_info, proxy_query).distinct()
        
        elif value == "no":
            # Return accounts where either:
            # - No browser/proxy info
            # - Browser proxy doesn't match any ProxyService entries
            return queryset.filter(
                ~has_proxy_info | ~proxy_query
            ).distinct()
        
        return queryset


class KDPDownloadSaleFilter(FilterSet):
    account = django_filters.CharFilter(field_name="kdp_account__username", lookup_expr="icontains", label="Account")

    class Meta:
        model = KDPDownloadSale
        fields = ("account", "download_sale_version", "status", "kdp_account__team")


class KDPDownloadSaleLogFilter(FilterSet):
    # account = django_filters.CharFilter(field_name="kdp_account__username", lookup_expr="icontains", label="Account")
    log = django_filters.CharFilter(field_name="log", lookup_expr="icontains", label="Log")
    created_at = DateTimeFromToRangeFilter(field_name="created_at", label="Create at", method="filter_created_at")
    auto_version = django_filters.CharFilter(field_name="kdp_account__auto_version", label="Auto version")
    sale_version = django_filters.CharFilter(field_name="kdp_account__download_sale_version", label="Sale version")
    list_username = django_filters.CharFilter(label="List Username", method="filter_list_username")

    # type = django_filters.CharFilter(field_name="type", lookup_expr="icontains", label="Type")

    class Meta:
        model = KDPDownloadSaleLog
        fields = ("list_username", "log", "type", "created_at", "kdp_account__team", "auto_version", "sale_version",
                  "kdp_account__status")

    def filter_created_at(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        # return queryset.filter(Q(created_at__gte=start, created_at__lte=stop))
        return queryset.filter(created_at__range=(start, stop))

    def filter_list_username(self, queryset, name, value):
        list_username = value.strip().split(',')
        return queryset.filter(kdp_account__username__in=list_username)


class KDPSaleFilter(FilterSet):
    account_tag = django_filters.CharFilter(label="Account Tags", method="filter_account_tag")
    title = django_filters.CharFilter(field_name="kdp_product_publish__title", lookup_expr="icontains", label="Title")
    ordered_at = DateTimeFromToRangeFilter(field_name="ordered_at", label="Ordered At", method="filter_ordered_at")
    submitted_on = DateTimeFromToRangeFilter(label="Submitted On", method="filter_submitted_on")
    marketplace = django_filters.ChoiceFilter(field_name="marketplace", choices=get_marketplace(), label="Marketplace")
    currency = django_filters.CharFilter(field_name="currency", lookup_expr="icontains", label="Currency")
    assign = django_filters.CharFilter(field_name="user", label="Assigned user", method="filter_assign")
    units_sold = django_filters.RangeFilter()
    related_user = django_filters.CharFilter(field_name="kdp_product_publish__related_users", label="Related User",
                                             method="filter_related")
    publish_date = DateTimeFromToRangeFilter(field_name="publish_date", label="Publish Date",
                                             method="filter_publish_date")
    list_username = django_filters.CharFilter(label="List Username", method="filter_list_username")
    list_asin = django_filters.CharFilter(label="List ASIN", method="filter_list_asin")
    kdp_account__id = django_filters.CharFilter(label="List ID Account", method="filter_list_id_of_id")
    user_role = django_filters.ChoiceFilter(choices=FILTER_ROLES, method="filter_role_user", label="Related User Role")
    has_publish_date = django_filters.ChoiceFilter(choices=FILTER_HAS_PUBLISH_DATE, method="filter_has_publish_date", label="Has Publish Date")

    class Meta:
        model = KDPSale
        fields = (
            "account_tag",
            "title",
            "kdp_account__status",
            "marketplace",
            "currency",
            "assign",
            "ordered_at",
            "submitted_on",
            "publish_date",
            "kdp_account__team",
            "units_sold",
            "kdp_product_publish__status",
            "kdp_product_publish__book_type",
            "user_role",
            "related_user",
            "has_publish_date",
            "kdp_account__id",
            "list_username",
            "list_asin",
        )

    def filter_account_tag(self, queryset, name, value):
        tags = value.strip(",").split(',')
        is_checked = tags.pop()

        if is_checked == 'true':
            return queryset.filter(reduce(operator.or_, (Q(kdp_account__tags__name=tag) for tag in tags))).distinct()
        else:
            for tag_name in tags:
                queryset = queryset.filter(kdp_account__tags__name=tag_name)
            return queryset

    def filter_list_id_of_id(self, queryset, name, value):
        list_id_of_id = value.strip(",").split(',')
        return queryset.filter(kdp_account__id__in=list_id_of_id)

    def filter_ordered_at(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(ordered_at__range=(start, stop))

    def filter_assign(self, queryset, name, value):
        return queryset.filter(kdp_account__assigned_users__username=value)

    def filter_related(self, queryset, name, value):
        if value == 'No_related_users':
            return queryset.filter(kdp_product_publish__related_users__isnull=True)
        return queryset.filter(kdp_product_publish__related_users__username=value)

    def filter_publish_date(self, queryset, name, value):                    
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(kdp_product_publish__publish_date__range=(start, stop))

    def filter_submitted_on(self, queryset, name, value):
        start = arrow.get(value.start).replace(
            hour=0, minute=0, second=0, tzinfo="Asia/Ho_Chi_Minh"
        )
        stop = arrow.get(value.stop).replace(
            hour=23, minute=59, second=59, tzinfo="Asia/Ho_Chi_Minh"
        )

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(kdp_product_publish__release_date__range=(start, stop))

    def filter_list_username(self, queryset, name, value):
        list_username = value.strip().split(',')
        return queryset.filter(kdp_account__username__in=list_username)

    def filter_list_asin(self, queryset, name, value):
        list_asin = value.strip().split(',')
        return queryset.filter(kdp_product_publish__asin__in=list_asin)

    def filter_role_user(self, queryset, name, value):
        return queryset.filter(kdp_product_publish__related_users__role=value)

    def filter_has_publish_date(self, queryset, value, name):
        if name == 'has_publish_date':
            return queryset.exclude(kdp_product_publish__publish_date__isnull=True)
        else:
            return queryset.filter(kdp_product_publish__publish_date__isnull=True)


class KDPPaymentFilter(FilterSet):
    account = django_filters.CharFilter(field_name="kdp_account__username", lookup_expr="icontains", label="Account")
    bank_number = django_filters.CharFilter(field_name="kdp_account__bank_number", lookup_expr="icontains",
                                            label="Bank Number")
    sale_period = DateTimeFromToRangeFilter(label="Sale period", method="filter_sale_period")
    payment_date = DateTimeFromToRangeFilter(field_name="payment_date", label="Payment date",
                                             method="filter_payment_date")
    marketplace = django_filters.CharFilter(field_name="marketplace", lookup_expr="icontains", label="Marketplace")
    payment_number = django_filters.CharFilter(field_name="payment_number", lookup_expr="icontains",
                                               label="Payment number")
    bank_provider = django_filters.ChoiceFilter(field_name="kdp_account__finance_bank__service__provider",
                                                choices=FINANCE_PROVIDERS, label="Bank provider")
    bank_service = django_filters.CharFilter(field_name="kdp_account__finance_bank__service__email",
                                             lookup_expr="icontains", label="Bank service")
    payout_amount = django_filters.RangeFilter()
    list_username = django_filters.CharFilter(label="List Username", method="filter_list_username")

    class Meta:
        model = KDPPayment
        fields = ("id", "account", "kdp_account__status", "payment_number", "marketplace", "status",
                  "bank_number", "payment_date", "sale_period", "payout_amount", "kdp_account__team", "finance_status",
                  "bank_provider", "bank_service", "list_username")

    def filter_sale_period(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(Q(sale_period_start__gte=start, sale_period_end__lte=stop))

    def filter_payment_date(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(Q(payment_date__gte=start, payment_date__lte=stop))

    def filter_list_username(self, queryset, name, value):
        list_username = value.strip().split(',')
        return queryset.filter(kdp_account__username__in=list_username)


class KDPAccountHistoryFilter(FilterSet):
    account_kdp = django_filters.CharFilter(field_name="account_kdp", lookup_expr="icontains", label="Account KDP")
    value_old = django_filters.CharFilter(field_name="value_old", lookup_expr="icontains", label="Value Old")
    value_new = django_filters.CharFilter(field_name="value_new", lookup_expr="icontains", label="Value New")
    created_at = DateTimeFromToRangeFilter(field_name="created_at", label="Create at", method="filter_created_at")

    class Meta:
        model = KDPAccountHistory
        fields = ("action", "edited_by", "account_kdp", "type", "value_old", "value_new", "created_at")

    def filter_created_at(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        # return queryset.filter(Q(created_at__gte=start, created_at__lte=stop))
        return queryset.filter(created_at__range=(start, stop))


class KDPAccountHistoryPublicFilter(FilterSet):
    account_kdp = django_filters.CharFilter(field_name="account_kdp", lookup_expr="icontains", label="Account KDP")
    value_old = django_filters.CharFilter(field_name="value_old", lookup_expr="icontains", label="Value Old")
    value_new = django_filters.CharFilter(field_name="value_new", lookup_expr="icontains", label="Value New")
    created_at = DateTimeFromToRangeFilter(field_name="created_at", label="Create at", method="filter_created_at")

    class Meta:
        model = KDPAccountHistory
        fields = ("account_kdp", "value_old", "value_new", "created_at")

    def filter_created_at(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        # return queryset.filter(Q(created_at__gte=start, created_at__lte=stop))
        return queryset.filter(created_at__range=(start, stop))


class KDPProductFilter(FilterSet):
    tags = django_filters.CharFilter(field_name="tags", label="Tags", method="filter_tags")
    # account_kdp = django_filters.CharFilter(field_name="kdp_account__username", lookup_expr="icontains",
    #                                         label="Account KDP")
    author = django_filters.CharFilter(field_name="author", lookup_expr="icontains", label="Author")
    total_units_sold = django_filters.RangeFilter()
    title = django_filters.CharFilter(field_name='title', lookup_expr="icontains", label="Title")
    related_user = django_filters.CharFilter(field_name="related_user", label="Related user", method="filter_related")
    # isbn = django_filters.CharFilter(field_name="isbn", lookup_expr="icontains", label="ISBN")
    publish_date = DateTimeFromToRangeFilter(field_name="publish_date", label="Publish Date",
                                             method="filter_publish_date")
    list_username = django_filters.CharFilter(label="List Username", method="filter_list_username")
    list_asin = django_filters.CharFilter(label="List ASIN", method="filter_list_asin")
    list_isbn = django_filters.CharFilter(label="List ISBN", method="filter_list_isbn")
    user_role = django_filters.ChoiceFilter(choices=FILTER_ROLES, method="filter_role_user", label="Related user Role")
    kdp_account__id = django_filters.CharFilter(label="List ID Account", method="filter_list_id_of_id")
    book_type = django_filters.ChoiceFilter(choices=get_book_types(), method="filter_book_type", label="Book Type")
    niche = django_filters.ChoiceFilter(choices=get_niches(), method="filter_niche", label="Niche")
    trademark_level = django_filters.ChoiceFilter(choices=TRADEMARK_LEVEL, method="filter_trademark_level", label="Trademark Level")
    has_publish_date = django_filters.ChoiceFilter(choices=FILTER_HAS_PUBLISH_DATE, method="filter_has_publish_date", label="Has Publish Date")
    
    class Meta:
        model = KDPProduct
        fields = ("publish_date", "title", "author", "kdp_account__status",
                  "tags", "total_units_sold", "kdp_account__team", "book_type", "niche", "ages", "trademark_level",
                  "related_user", "status", "user_role", "has_publish_date",
                  "kdp_account__id", "list_asin", "list_isbn", "list_username")

    def filter_trademark_level(self, queryset, name, value):
        return queryset.filter(trademark_level__icontains=value)
    def filter_niche(self, queryset, name, value):
        if value == 'none':
            return queryset.filter(niche__isnull=True)
        else:
            return queryset.filter(niche__id=value)

    def filter_book_type(self, queryset, name, value):
        if value == 'none':
            return queryset.filter(book_type__isnull=True)
        else:
            return queryset.filter(book_type__id=value)

    def filter_list_id_of_id(self, queryset, name, value):
        list_id_of_id = value.strip(",").split(',')
        return queryset.filter(kdp_account__id__in=list_id_of_id)

    def filter_tags(self, queryset, name, value):
        list_tags = value.strip(",").split(',')
        for name in list_tags:
            if name == 'No Tag':
                queryset = queryset.filter(tags__isnull=True)
            else:
                queryset = queryset.filter(tags__name=name)
        return queryset

    # def filter_type(self, queryset, value, name):
    #     if name == 'none':
    #         return queryset.filter(type__isnull=True)
    #     else:
    #         return queryset.filter(type=name)

    def filter_related(self, queryset, name, value):
        if value == 'No_related_users':
            return queryset.filter(related_users__isnull=True)
        return queryset.filter(related_users__username=value)

    def filter_publish_date(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        # return queryset.filter(Q(created_at__gte=start, created_at__lte=stop))
        return queryset.filter(publish_date__range=(start, stop))

    def filter_has_publish_date(self, queryset, value, name):
        if name == 'has_publish_date':
            return queryset.exclude(publish_date__isnull=True)
        else:
            return queryset.filter(publish_date__isnull=True)

    def filter_list_username(self, queryset, name, value):
        list_username = value.strip().split(',')
        return queryset.filter(kdp_account__username__in=list_username)

    def filter_list_asin(self, queryset, name, value):
        list_asin = value.strip().split(',')
        return queryset.filter(asin__in=list_asin)

    def filter_list_isbn(self, queryset, name, value):
        list_isbn = value.strip().split(',')
        return queryset.filter(isbn__in=list_isbn)

    def filter_role_user(self, queryset, name, value):
        return queryset.filter(related_users__role=value)


class KDPEmailFilter(FilterSet):
    account = django_filters.CharFilter(field_name="kdp_account__username", lookup_expr="icontains", label="Account")
    date = DateTimeFromToRangeFilter(field_name="date", label="Date", method="filter_date")
    title = django_filters.CharFilter(field_name="title", lookup_expr="icontains", label="Email Title")
    team = django_filters.ChoiceFilter(choices=get_teams(), label="Team", method="filter_team")
    status = django_filters.ChoiceFilter(choices=get_status_email(), label="Status", method="filter_status")
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains", label="Email Name")
    email_forward = django_filters.CharFilter(field_name="email_forward__username", lookup_expr="icontains",
                                              label="Email Forward")
    content = django_filters.CharFilter(field_name="content", lookup_expr="icontains", label="Email Content")

    class Meta:
        model = KDPEmail
        fields = ("id", "date", "account", "kdp_account__status", "name", "title", "status", "team", "email_forward")

    def filter_date(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        # return queryset.filter(Q(date__gte=start, date__lte=stop))
        return queryset.filter(date__range=(start, stop))

    def filter_team(self, queryset, value, name):
        if name == 'none':
            return queryset.filter(Q(kdp_account__team__isnull=True) | Q(email_forward__team__isnull=True))
        else:
            return queryset.filter(Q(kdp_account__team__name=name) | Q(email_forward__team__name=name))

    def filter_status(self, queryset, value, name):
        if name == 'none':
            return queryset.filter(status__isnull=True)
        else:
            return queryset.filter(status=name)


class KDPTeamFilter(FilterSet):
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains", label="Name")
    code = django_filters.CharFilter(field_name="code", lookup_expr="icontains", label="Code")
    member = django_filters.CharFilter(label="Member", method="filter_member")
    leader = django_filters.CharFilter(label="Leader", method="filter_leader")

    class Meta:
        model = KDPTeam
        fields = ("name", "code", "member", "leader")

    def filter_member(self, queryset, name, value):
        return queryset.filter(assigned_users__username=value)

    def filter_leader(self, queryset, name, value):
        return queryset.filter(
            Q(assigned_leader__username=value))


class KDPTeamDetailFilter(FilterSet):
    class Meta:
        model = User
        fields = ("username", "first_name", "last_name")


class KDPPaymentHistoryFilter(FilterSet):
    account_kdp = django_filters.CharFilter(field_name="account_kdp", lookup_expr="icontains", label="Account KDP")
    value_old = django_filters.CharFilter(field_name="value_old", lookup_expr="icontains", label="Value Old")
    value_new = django_filters.CharFilter(field_name="value_new", lookup_expr="icontains", label="Value New")
    created_at = DateTimeFromToRangeFilter(field_name="created_at", label="Create at", method="filter_created_at")
    payment_number = django_filters.CharFilter(field_name="payment_number", lookup_expr="icontains",
                                               label="Payment number")

    class Meta:
        model = KDPPaymentHistory
        fields = (
            "created_at", "action", "edited_by", "account_kdp", "payment_number", "type", "value_old", "value_new")

    def filter_created_at(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        # return queryset.filter(Q(created_at__gte=start, created_at__lte=stop))
        return queryset.filter(created_at__range=(start, stop))


class KDPCustomerCareFilter(FilterSet):
    account = django_filters.CharFilter(field_name="kdp_account__username", lookup_expr="icontains", label="Account")
    edited_by = django_filters.CharFilter(field_name="edited_by__username", lookup_expr="icontains", label="Edited By")
    created_at = DateTimeFromToRangeFilter(field_name="created_at", label="Create at", method="filter_created_at")
    reason = django_filters.CharFilter(field_name="reason", lookup_expr="icontains", label="Reason")
    content = django_filters.CharFilter(field_name="content", lookup_expr="icontains", label="Content")

    class Meta:
        model = KDPCustomerCare
        fields = ("created_at", "edited_by", "type", "account", "reason", "content")

    def filter_created_at(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        # return queryset.filter(Q(created_at__gte=start, created_at__lte=stop))
        return queryset.filter(created_at__range=(start, stop))


class KDPProductTagFilter(FilterSet):
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains", label="Name")
    slug = django_filters.CharFilter(field_name="slug", lookup_expr="icontains", label="Slug")
    description = django_filters.CharFilter(field_name="description", lookup_expr="icontains", label="Description")

    class Meta:
        model = KDPProductTag
        fields = ("id", "name", "slug", "description")


class KDPBookTypeFilter(FilterSet):
    sub_type = django_filters.CharFilter(field_name="sub_type", lookup_expr="icontains", label="Sub Type")
    code = django_filters.CharFilter(field_name="code", lookup_expr="icontains", label="Code")

    class Meta:
        model = KDPBookType
        fields = ("id", "type", "sub_type", "code")


class KDPAuthorFilter(FilterSet):
    list_id = django_filters.CharFilter(label="List ID", method="filter_list_id")
    list_username = django_filters.CharFilter(
        label="List Username", method="filter_list_username"
    )
    list_author = django_filters.CharFilter(
        label="List Author", method="filter_list_author"
    )

    class Meta:
        model = KDPAccount
        fields = ("list_id", "list_username", "list_author")

    def filter_list_id(self, queryset, name, value):
        list_id = value.strip().split(",")
        ids = []
        for pk in list_id:
            if pk:
                ids.append(pk)
        return queryset.filter(id__in=ids)

    def filter_list_username(self, queryset, name, value):
        list_username = value.strip().split(",")
        return queryset.filter(username__in=list_username)

    def filter_list_author(self, queryset, name, value):
        authors = [author.strip() for author in value.split(",") if author.strip()]
        if not authors:
            return queryset

        query = Q()
        for author in authors:
            query |= Q(kdpproductpublish__author__icontains=author)

        return queryset.filter(query).distinct()


class KDPNicheFilter(FilterSet):
    niche = django_filters.CharFilter(field_name="niche", lookup_expr="icontains", label="Niche")
    sub_niche = django_filters.CharFilter(field_name="sub_niche", lookup_expr="icontains", label="Sub Niche")
    code = django_filters.CharFilter(field_name="code", lookup_expr="icontains", label="Code")

    class Meta:
        model = KDPNiche
        fields = ("id", "niche", "sub_niche", "code")


def get_status_email_forward():
    _TEMP = []
    try:
        for item in KDPEmailForward.objects.values('status').distinct().order_by():
            if item['status'] is not None:
                _TEMP.append((item['status'], item['status']))
    except:
        pass
    return _TEMP


class KDPEmailForwardFilter(FilterSet):
    status = django_filters.ChoiceFilter(choices=get_status_email_forward(), label="Status", method="filter_status")
    username = django_filters.CharFilter(field_name="username", lookup_expr="icontains", label="Username")
    note = django_filters.CharFilter(field_name="note", lookup_expr="icontains", label="Note")

    class Meta:
        model = KDPEmailForward
        fields = ("id", "team", "username", "password", "note", "status")

    def filter_status(self, queryset, name, value):
        return queryset.filter(status__icontains=value)


class KDPProductPublishFilter(FilterSet):
    publish_date = DateTimeFromToRangeFilter(field_name="publish_date", label="Publish Date", method="filter_publish_date")
    title = django_filters.CharFilter(field_name="title", lookup_expr="icontains", label="Title")
    author = django_filters.CharFilter(field_name="author", lookup_expr="icontains", label="Author")
    auto_version = django_filters.CharFilter(field_name="kdp_account__auto_version", label="Auto Version")
    total_units_sold = django_filters.RangeFilter()
    last_edit_date = DateTimeFromToRangeFilter(field_name="last_edit_date", label="Modified on", method="filter_last_edit_date")
    release_date = DateTimeFromToRangeFilter(field_name="release_date", label="Submitted on", method="filter_release_date")
    book_type = django_filters.ChoiceFilter(choices=get_book_types(), method="filter_book_type", label="Book Type")
    niche = django_filters.ChoiceFilter(choices=get_niches(), method="filter_niche", label="Niche")
    marketplace = django_filters.ChoiceFilter(choices=get_marketplace(), method='filter_marketplace', label="Marketplace")
    participant = django_filters.CharFilter(field_name="participant", label="Participant", method="filter_participant")
    has_asin = django_filters.ChoiceFilter(choices=FILTER_HAS_ASIN, method="filter_has_asin", label="Has ASIN")
    has_publish_date = django_filters.ChoiceFilter(choices=FILTER_HAS_PUBLISH_DATE, method="filter_has_publish_date", label="Has Publish Date")
    has_total_units_sold = django_filters.ChoiceFilter(choices=FILTER_PRODUCT_HAS_TOTAL_UNITS_SOLD, method="filter_has_total_units_sold", label="Has Total Units Sold")
    list_username = django_filters.CharFilter(label="List Username Accounts", method="filter_list_username")
    list_asin = django_filters.CharFilter(label="List ASIN", method="filter_list_asin")
    product_tag = django_filters.CharFilter(field_name="tags", label="Product Tags", method="filter_product_tag")
    list_isbn = django_filters.CharFilter(label="List ISBN", method="filter_list_isbn")
    list_id_account = django_filters.CharFilter(label="List Account ID", method="filter_list_id_account")
    list_author = django_filters.CharFilter(label="List Author", method="filter_list_author")
    account_tag = django_filters.CharFilter(label="Account Tags", method="filter_account_tag")

    class Meta:
        model = KDPProductPublish
        fields = (
            "account_tag",
            "id",
            "publish_date",
            "title",
            "author",
            "status",
            "auto_version",
            "kdp_account__status",
            "total_units_sold",
            "last_edit_date",
            "release_date",
            "book_type",
            "niche",
            "ages",
            "trademark_level",
            "kdp_account__team",
            "marketplace",
            "participant",
            "product_tag",
            "has_asin",
            "has_publish_date",
            "has_total_units_sold",
            "list_author",
            "list_asin",
            "list_isbn",
            "list_username",
            "list_id_account",
        )

    def filter_account_tag(self, queryset, name, value):
        tags = value.strip(",").split(',')
        is_checked = tags.pop()

        if is_checked == 'true':
            return queryset.filter(reduce(operator.or_, (Q(kdp_account__tags__name=tag) for tag in tags))).distinct()
        else:
            for tag_name in tags:
                queryset = queryset.filter(kdp_account__tags__name=tag_name)
            return queryset

    def filter_publish_date(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(publish_date__range=(start, stop))

    def filter_last_edit_date(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(last_edit_date__range=(start, stop))

    def filter_release_date(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(release_date__range=(start, stop))

    def filter_book_type(self, queryset, name, value):
        if value == 'none':
            return queryset.filter(book_type__isnull=True)
        else:
            return queryset.filter(book_type__id=value)

    def filter_niche(self, queryset, name, value):
        if value == 'none':
            return queryset.filter(niche__isnull=True)
        else:
            return queryset.filter(niche__id=value)

    def filter_marketplace(self, queryset, name, value):
        return queryset.filter(kdpsale__marketplace=value).distinct()

    def filter_participant(self, queryset, name, value):
        if value == 'no_participant':
            return queryset.filter(related_users__isnull=True)
        return queryset.filter(related_users__username=value)

    def filter_product_tag(self, queryset, name, value):
        list_tags = value.strip(",").split(',')
        for name in list_tags:
            if name == 'No Tag':
                queryset = queryset.filter(tags__isnull=True)
            else:
                queryset = queryset.filter(tags__name=name)
        return queryset

    def filter_has_asin(self, queryset, value, name):
        if name == 'no_asin':
            return queryset.filter(Q(asin__isnull=True) | Q(asin=''))
        elif name == 'has_asin':
            return queryset.filter(asin__isnull=False).exclude(asin='')
        else:
            return queryset

    def filter_has_publish_date(self, queryset, value, name):
        if name == 'no_publish_date':
            return queryset.filter(publish_date__isnull=True)
        elif name == 'has_publish_date':
            return queryset.filter(publish_date__isnull=False)
        else:
            return queryset

    def filter_has_total_units_sold(self, queryset, value, name):
        if name == 'no_total_units_sold':
            return queryset.filter(total_units_sold=0)
        elif name == 'has_total_units_sold':
            return queryset.filter(total_units_sold__gt=0)
        else:
            return queryset

    def filter_list_asin(self, queryset, name, value):
        list_asin = value.strip().split(',')
        return queryset.filter(asin__in=list_asin)

    def filter_list_isbn(self, queryset, name, value):
        list_isbn = value.strip().split(',')
        return queryset.filter(isbn__in=list_isbn)

    def filter_list_username(self, queryset, name, value):
        list_username = value.strip().split(',')
        return queryset.filter(kdp_account__username__in=list_username)

    def filter_list_author(self, queryset, name, value):
        authors = [author.strip() for author in value.split(",") if author.strip()]
        if not authors:
            return queryset
        
        query = Q()
        for author in authors:
            query |= Q(author__icontains=author)
        
        return queryset.filter(query)

    def filter_list_id_account(self, queryset, name, value):
        listAcount = value.strip(",").split(',')
        return queryset.filter(kdp_account__id__in=listAcount)


class KDPProductPublishHistoryFilter(FilterSet):
    created_at = DateTimeFromToRangeFilter(field_name="created_at", label="Create at", method="filter_created_at")
    value_old = django_filters.CharFilter(field_name="value_old", lookup_expr="icontains", label="Value Old")
    value_new = django_filters.CharFilter(field_name="value_new", lookup_expr="icontains", label="Value New")

    class Meta:
        model = KDPProductPublishHistory
        fields = ("created_at", "kdp_product_publish__id", "type", "value_old", "value_new")

    def filter_created_at(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        # return queryset.filter(Q(created_at__gte=start, created_at__lte=stop))
        return queryset.filter(created_at__range=(start, stop))


class KDPDownloadProductPublishFilter(FilterSet):
    account = django_filters.CharFilter(field_name="kdp_account__username", lookup_expr="icontains",
                                        label="KDP Account")
    publish_csv_name = django_filters.CharFilter(field_name="publish_csv_name", lookup_expr="icontains",
                                                 label="Publish CSV name")
    created_at = DateTimeFromToRangeFilter(field_name="created_at", label="Create at", method="filter_created_at")

    class Meta:
        model = KDPDownloadProductPublish
        fields = ("account", "kdp_account__team", "publish_csv_name", "created_at", "status")

    def filter_created_at(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        # return queryset.filter(Q(created_at__gte=start, created_at__lte=stop))
        return queryset.filter(created_at__range=(start, stop))


class KDPPersonalReportFilter(FilterSet):
    title = django_filters.CharFilter(field_name="kdp_product_publish__title", lookup_expr="icontains", label="Title")
    created_at = DateTimeFromToRangeFilter(field_name="ordered_at", label="Ordered at", method="filter_ordered_at")
    units_sold = django_filters.RangeFilter()
    related_user = django_filters.CharFilter(field_name="kdp_product_publish__related_users", label="Related user",
                                             method="filter_related")
    publish_date = DateTimeFromToRangeFilter(field_name="publish_date", label="Publish date",
                                             method="filter_publish_date")
    list_username = django_filters.CharFilter(label="List Username", method="filter_list_username")
    list_asin = django_filters.CharFilter(label="List ASIN", method="filter_list_asin")

    class Meta:
        model = KDPSale
        fields = ("title", "list_username", "kdp_account__status", "marketplace", "list_asin", "created_at",
                  "publish_date", "kdp_account__team", "units_sold", "related_user", "kdp_product_publish__book_type",)

    def filter_ordered_at(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        # return queryset.filter(Q(ordered_at__gte=start, ordered_at__lte=stop))
        return queryset.filter(ordered_at__range=(start, stop))

    def filter_related(self, queryset, name, value):
        return queryset.filter(kdp_product_publish__related_users__username=value)

    def filter_publish_date(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(kdp_product_publish__publish_date__range=(start, stop))

    def filter_product_type(self, queryset, value, name):
        if name == 'none':
            return queryset.filter(kdp_product_publish__book_type__isnull=True)
        else:
            return queryset.filter(kdp_product_publish__book_type=name)

    def filter_list_username(self, queryset, name, value):
        list_username = value.strip().split(',')
        return queryset.filter(kdp_account__username__in=list_username)

    def filter_list_asin(self, queryset, name, value):
        list_asin = value.strip().split(',')
        return queryset.filter(kdp_product_publish__asin__in=list_asin)
