import arrow
import django_filters
from django.conf import settings
from django_filters import FilterSet, DateTimeFromToRangeFilter

from kdp.models import KDPTeam
from .models import InfoService, MailService, ProxyService, Supplier


FILTER_TEAM = [
    ('none', "No team"),
]

FILTER_HAS_KDP_ACCOUNTS = (
    ('has_kdp_accounts', 'Has KDP Accounts'),
    ('has_no_kdp_accounts', 'Has No KDP Accounts'),
)

FILTER_TYPE = (
    ('hotmail', 'Hotmail'),
    ('gmail', 'Gmail'),
    ('email', 'Email'),
    ('none', 'None'),
)

FILTER_STATUS = (
    ('live', 'Live'),
    ('verifying', 'Verifying'),
    ('die', 'Die'),
)

FILTER_HAS_TOTAL_UNITS_SOLD = (
    ("all_time", "All Time"),
    ("3_months", "Last 3 Months"),
    ("6_months", "Last 6 Months"),
    ("12_months", "Last 12 Months"),
)


def get_teams():
    _TEMP = FILTER_TEAM.copy()
    try:
        for item in KDPTeam.objects.all():
            _TEMP.append((item.name, item.name))
    except:
        pass
    return _TEMP


def get_proxy_timezones():
    _TEMP = [("None", "No Time Zone")]

    for item in ProxyService.objects.values("timezone").distinct():
        _TEMP.append((item["timezone"], item["timezone"]))

    return _TEMP


def get_supplier(service):
    _TEMP = [('none', 'no supplier')]
    try:
        for item in service.objects.order_by().values('supplier__name').distinct():
            if item['supplier__name']:
                _TEMP.append((item['supplier__name'], item['supplier__name']))
    except:
        pass
    return _TEMP


class InfoServiceFilter(FilterSet):
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains", label="Name")
    city = django_filters.CharFilter(field_name="city", lookup_expr="icontains", label="City")
    address = django_filters.CharFilter(field_name="address", lookup_expr="icontains", label="Address")
    state = django_filters.CharFilter(field_name="state", lookup_expr="icontains", label="State")
    zipcode = django_filters.CharFilter(field_name="zipcode", lookup_expr="icontains", label="Zipcode")
    ssn = django_filters.CharFilter(field_name="ssn", lookup_expr="icontains", label="SSN")
    phone = django_filters.CharFilter(field_name="phone", lookup_expr="icontains", label="Phone")
    note = django_filters.CharFilter(field_name="note", lookup_expr="icontains", label="Note")
    dob = DateTimeFromToRangeFilter(field_name="dob", label="Dob", method="filter_dob")
    supplier = django_filters.ChoiceFilter(choices=get_supplier(InfoService), label="Supplier",
                                           method="filter_supplier")

    class Meta:
        model = InfoService
        fields = ('id', 'supplier', 'name', 'city', 'address', 'state', 'zipcode', 'ssn', 'phone', 'dob', 'note')

    def filter_dob(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(dob__range=(start, stop))

    def filter_supplier(self, queryset, value, name):
        if name == 'none':
            return queryset.filter(supplier__name__isnull=True)
        else:
            return queryset.filter(supplier__name=name)


class MailServiceFilter(FilterSet):
    username = django_filters.CharFilter(field_name="username", lookup_expr="icontains", label="Username")
    password = django_filters.CharFilter(field_name="password", lookup_expr="icontains", label="Password")
    mail_2fa = django_filters.CharFilter(field_name="mail_2fa", lookup_expr="icontains", label="Mail 2FA")
    note = django_filters.CharFilter(field_name="note", lookup_expr="icontains", label="Note")
    recovery = django_filters.CharFilter(field_name="recovery", lookup_expr="icontains", label="Recovery")
    scan_status = django_filters.CharFilter(field_name="scan_status", lookup_expr="icontains", label="Scan Status")
    team = django_filters.ChoiceFilter(choices=get_teams(), label="Team", method="filter_team")
    supplier = django_filters.ChoiceFilter(choices=get_supplier(MailService), label="Supplier", method="filter_supplier")
    kdp_account = django_filters.CharFilter(field_name="kdp_account__username", lookup_expr="icontains", label="KDP Account")
    has_kdp_accounts = django_filters.ChoiceFilter(choices=FILTER_HAS_KDP_ACCOUNTS, method="filter_has_kdp_accounts", label="Has KDP Accounts")
    type = django_filters.ChoiceFilter(choices=FILTER_TYPE, method="filter_type", label="Type")
    status = django_filters.ChoiceFilter(choices=FILTER_STATUS, label="Status")
    has_total_units_sold = django_filters.ChoiceFilter(
        choices=FILTER_HAS_TOTAL_UNITS_SOLD,
        method="filter_has_total_units_sold",
        label="Has Total Units Sold",
    )

    class Meta:
        model = MailService
        fields = (
            "id",
            "supplier",
            "username",
            "password",
            "mail_2fa",
            "note",
            "kdp_account",
            "recovery",
            "scan_status",
            "team",
            "status",
            "type",
            "has_kdp_accounts",
            "has_total_units_sold",
        )

    def filter_team(self, queryset, value, name):
        if name == 'none':
            return queryset.filter(team__isnull=True)
        else:
            return queryset.filter(team__name=name)

    def filter_supplier(self, queryset, value, name):
        if name == 'none':
            return queryset.filter(supplier__name__isnull=True)
        else:
            return queryset.filter(supplier__name=name)

    def filter_has_kdp_accounts(self, queryset, value, name):
        if name == 'has_no_kdp_accounts':
            return queryset.filter(kdp_account__isnull=True)
        else:
            return queryset.filter(kdp_account__isnull=False)

    def filter_type(self, queryset, value, name):
        if name == 'none':
            return queryset.filter(type__isnull=True)
        else:
            return queryset.filter(type=name)

    def filter_has_total_units_sold(self, queryset, name, value):
        if value == 'all_time':
            return queryset.filter(kdp_account__total_units_sold_all_time__gt=0)
        elif value == '3_months':
            return queryset.filter(kdp_account__total_units_sold_3m__gt=0)
        elif value == '6_months':
            return queryset.filter(kdp_account__total_units_sold_6m__gt=0)
        elif value == '12_months':
            return queryset.filter(kdp_account__total_units_sold_12m__gt=0)
        return queryset


class ProxyServiceFilter(FilterSet):
    ip = django_filters.CharFilter(field_name="ip", lookup_expr="icontains", label="IP")
    port = django_filters.CharFilter(field_name="port", lookup_expr="icontains", label="Port")
    username = django_filters.CharFilter(field_name="username", lookup_expr="icontains", label="Username")
    password = django_filters.CharFilter(field_name="password", lookup_expr="icontains", label="Password")
    country = django_filters.CharFilter(field_name="country", lookup_expr="icontains", label="Country")
    region = django_filters.CharFilter(field_name="region", lookup_expr="icontains", label="Region")
    city = django_filters.CharFilter(field_name="city", lookup_expr="icontains", label="City")
    timezone = django_filters.ChoiceFilter(field_name="timezone", choices=get_proxy_timezones(), label="Time Zone")
    note = django_filters.CharFilter(field_name="note", lookup_expr="icontains", label="Note")
    total_kdp_account = django_filters.RangeFilter()
    supplier = django_filters.ChoiceFilter(choices=get_supplier(ProxyService), label="Supplier",
                                           method="filter_supplier")
    list_ip = django_filters.CharFilter(label="List Proxy IP", method="filter_list_ip")

    class Meta:
        model = ProxyService
        fields = (
            "id",
            "supplier",
            "ip",
            "port",
            "username",
            "password",
            "country",
            "region",
            "city",
            "timezone",
            "type",
            "note",
            "total_kdp_account",
            "status",
            "list_ip",
        )

    def filter_supplier(self, queryset, value, name):
        if name == 'none':
            return queryset.filter(supplier__name__isnull=True)
        else:
            return queryset.filter(supplier__name=name)

    def filter_list_ip(self, queryset, name, value):
        list_ip = value.strip().split(',')
        return queryset.filter(ip__in=list_ip)


class SupplierFilter(FilterSet):
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains", label="Name")
    phone = django_filters.CharFilter(field_name="phone", lookup_expr="icontains", label="Phone")
    address = django_filters.CharFilter(field_name="address", lookup_expr="icontains", label="Address")
    note = django_filters.CharFilter(field_name="note", lookup_expr="icontains", label="Note")

    class Meta:
        model = Supplier
        fields = ('id', 'name', 'phone', 'address', 'note')


class MailServicePublisherFilter(FilterSet):
    username = django_filters.CharFilter(field_name="username", lookup_expr="icontains", label="Username")
    note = django_filters.CharFilter(field_name="note", lookup_expr="icontains", label="Note")
    kdp_account = django_filters.CharFilter(field_name="kdp_account__username", lookup_expr="icontains", label="KDP Account")

    class Meta:
        model = MailService
        fields = ('id', 'username', 'note', 'kdp_account', 'status')
