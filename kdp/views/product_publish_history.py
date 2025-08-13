from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django_tables2 import RequestConfig

from kdp.filters import KDPProductPublishHistoryFilter
from kdp.models import KDPProductPublishHistory, KDPPayment
from kdp.tables import KDPProductPublishHistoryTable
from newmoon.decorators import superuser_required


@superuser_required
def list_product_publish_history(request):
    data = request.GET.copy()
    qs = KDPProductPublishHistory.objects.order_by("-created_at").all()
    _filter = KDPProductPublishHistoryFilter(request=request, data=data, queryset=qs)
    table = KDPProductPublishHistoryTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=30)

    return render(
        request,
        'kdp/product_publish/product_publish_history.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


