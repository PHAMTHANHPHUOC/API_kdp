from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django_tables2 import RequestConfig

from kdp.filters import KDPPaymentHistoryFilter
from kdp.models import KDPPaymentHistory, KDPPayment
from kdp.tables import KDPPaymentHistoryTable
from newmoon.decorators import superuser_required


@superuser_required
def list_kdp_payment_history(request):
    data = request.GET.copy()
    qs = KDPPaymentHistory.objects.order_by("-created_at").all()
    _filter = KDPPaymentHistoryFilter(request=request, data=data, queryset=qs)
    table = KDPPaymentHistoryTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=30)

    return render(
        request,
        'kdp/payment_history.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


