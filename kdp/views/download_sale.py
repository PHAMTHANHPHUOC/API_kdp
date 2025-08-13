from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django_tables2 import RequestConfig

from kdp.filters import KDPDownloadSaleFilter
from kdp.models import KDPDownloadSale
from kdp.tables import KDPDownloadSaleTable
from newmoon.decorators import superuser_required
from ..tasks.kdp_download_sale import read_json_sale
from django.conf import settings
from django.contrib import messages
from django.urls import reverse
from django.shortcuts import render, redirect


@superuser_required
def list_download_csv(request):
    data = request.GET.copy()
    qs = KDPDownloadSale.objects.order_by("-created_at").all()
    _filter = KDPDownloadSaleFilter(request=request, data=data, queryset=qs)
    table = KDPDownloadSaleTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)

    return render(
        request,
        'kdp/download_sale.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@login_required
@superuser_required
def task_download_sale(request):
    if request.method == "POST":
        print("Se thong bao completed thong qua Notification Telegram")
        messages.success(request, "Se thong bao completed thong qua Notification Telegram")
        if settings.DEBUG:
            read_json_sale()
        else:
            read_json_sale.delay()

    base_url = reverse('kdp:list_download_sale')
    data = request.POST.copy()
    if "csrfmiddlewaretoken" in data:
        del data["csrfmiddlewaretoken"]
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"

    return redirect(url)
