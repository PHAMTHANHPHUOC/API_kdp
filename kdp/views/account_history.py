from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django_tables2 import RequestConfig

from kdp.filters import KDPAccountHistoryFilter, KDPAccountHistoryPublicFilter
from kdp.models import KDPAccountHistory, KDPAccount
from kdp.tables import KDPAccountHistoryTable, KDPAccountHistoryPublicTable
from newmoon.decorators import superuser_required, role_required
from ..csv.account_history import export_csv_account_history_with_filter as csv_export_csv_account_history_with_filter, \
    export_csv_account_history_public_with_filter as csv_export_csv_account_history_public_with_filter


@superuser_required
def list_kdp_account_history(request):
    data = request.GET.copy()
    qs = KDPAccountHistory.objects.order_by("-created_at").all()
    _filter = KDPAccountHistoryFilter(request=request, data=data, queryset=qs)
    table = KDPAccountHistoryTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=30)

    return render(
        request,
        'kdp/account_history/accounts_history.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@superuser_required
def export_csv_account_history_with_filter(request):
    return csv_export_csv_account_history_with_filter(request=request)


@login_required
@role_required(["leader", "publisher"])
def list_kdp_account_history_public(request):
    data = request.GET.copy()
    qs = KDPAccountHistory.objects.filter(type='change_username').order_by("-created_at").all()
    _filter = KDPAccountHistoryPublicFilter(request=request, data=data, queryset=qs)
    table = KDPAccountHistoryPublicTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=30)

    return render(
        request,
        'kdp/account_history/accounts_history_public.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@login_required
@role_required(["leader", "publisher"])
def export_csv_account_history_public_with_filter(request):
    return csv_export_csv_account_history_public_with_filter(request=request)
