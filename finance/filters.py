import arrow
import django_filters
from django.conf import settings
from django_filters import FilterSet, DateTimeFromToRangeFilter
from .models import FService, Transaction, ReceivingBank, TransactionUpload
from kdp.models import KDPTeam


class ServiceFilter(FilterSet):
    email = django_filters.CharFilter(field_name='email', lookup_expr='icontains', label='Email')
    used_by = django_filters.CharFilter(field_name="used_by__username", lookup_expr='icontains', label="Used By")

    class Meta:
        model = FService
        fields = ('id', 'email', 'provider', 'status', 'used_by')


def get_kdp_teams():
    _TEMP = []
    try:
        for item in KDPTeam.objects.all():
            _TEMP.append((item.id, item.name))
    except:
        pass
    return _TEMP


TRANSACTION_BANK_FILTER_STATUS = (
    ('not_any_account', 'Not any account'),
    ('has_account', 'Has account')
)


class TransactionFilter(FilterSet):
    description = django_filters.CharFilter(field_name='description', lookup_expr='icontains', label='Description')
    service = django_filters.CharFilter(field_name='service__email', lookup_expr='icontains', label='Service')
    received_at = DateTimeFromToRangeFilter(field_name="received_at", label="Received at", method="filter_received_at")
    bank = django_filters.CharFilter(field_name='bank__bank_number', lookup_expr='icontains', label='Bank number')
    team = django_filters.ChoiceFilter(field_name='kdp_account__team', choices=get_kdp_teams(), label='Team')
    bank_alone = django_filters.ChoiceFilter(choices=TRANSACTION_BANK_FILTER_STATUS, method="filter_bank_alone", label='Bank account')
    kdp_username = django_filters.CharFilter(field_name='kdp_account__username', lookup_expr='icontains', label='KDP account')

    class Meta:
        model = Transaction
        fields = ('id', 'code', 'description', 'service', 'service__provider', 'amount', 'currency', 'status',
                  'received_at', 'bank', 'type', 'bank_alone', 'kdp_username')

    def filter_received_at(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(received_at__range=(start, stop))

    def filter_bank_alone(self, queryset, name, value):
        if value == "not_any_account":
            return queryset.filter(bank__total_kdp_account=0)
        elif value == "has_account":
            return queryset.filter(bank__total_kdp_account__gte=1)


class ReceivingBankFilter(FilterSet):
    bank_number = django_filters.CharFilter(field_name='bank_number', lookup_expr='iendswith', label='Bank number')
    account = django_filters.CharFilter(field_name="kdp_accounts", label="Account KDP", method="filter_account_kdp")
    total_kdp_account = django_filters.RangeFilter()

    class Meta:
        model = ReceivingBank
        fields = ("bank_number", "service__email", "bank_country", "service__provider", "currency", "total_kdp_account", "account")

    def filter_account_kdp(self, queryset, name, value):
        return queryset.filter(kdp_accounts__username=value)

class TransactionUploadFilter(FilterSet):
    upload_name = django_filters.CharFilter(field_name='upload_name', lookup_expr='icontains', label='Upload name')

    class Meta:
        model = TransactionUpload
        fields = ["id", "upload_name", "service__provider", "created_at", "status"]
