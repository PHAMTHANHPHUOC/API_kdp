from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django_tables2 import RequestConfig

from kdp.filters import KDPDownloadProductPublishFilter
from kdp.models import KDPDownloadProductPublish
from kdp.tables import KDPDownloadProductPublishTable
from newmoon.decorators import superuser_required
from ..tasks.product_publish import read_json_product
from django.conf import settings
from django.contrib import messages
from django.urls import reverse
from django.shortcuts import render, redirect


@superuser_required
def list_download_csv_product(request):
    data = request.GET.copy()
    qs = KDPDownloadProductPublish.objects.order_by("-created_at").only("kdp_account__username", "kdp_account__team", "kdp_account__status", "publish_csv_name", "created_at", "status").all()
    _filter = KDPDownloadProductPublishFilter(request=request, data=data, queryset=qs)
    table = KDPDownloadProductPublishTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=30)

    return render(
        request,
        'kdp/product_publish/download_product.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@login_required
@superuser_required
def task_download_product(request):
    if request.method == "POST":
        print("Se thong bao completed thong qua Notification Telegram")
        messages.success(request, "Se thong bao completed thong qua Notification Telegram")
        if settings.DEBUG:
            read_json_product()
        else:
            read_json_product.delay()

    base_url = reverse('kdp:list_download_product')
    data = request.POST.copy()
    if "csrfmiddlewaretoken" in data:
        del data["csrfmiddlewaretoken"]
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"

    return redirect(url)
