from django.http import JsonResponse
from django.shortcuts import render
from django_tables2 import RequestConfig

from kdp.filters import KDPDownloadSaleLogFilter
from kdp.models import KDPDownloadSaleLog
from kdp.tables import KDPDownloadSaleLogTable
from newmoon.decorators import superuser_required
from ..csv.download_sale_log import \
    export_csv_download_sale_log_with_filter as csv_export_csv_download_sale_log_with_filter


@superuser_required
def list_download_sale_log(request):
    data = request.GET.copy()
    qs = KDPDownloadSaleLog.objects.order_by("-created_at").all()
    _filter = KDPDownloadSaleLogFilter(request=request, data=data, queryset=qs)
    table = KDPDownloadSaleLogTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)

    return render(
        request,
        'kdp/download_sale_log.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@superuser_required
def bulk_edit_download_sale_log(request):
    if request.method == "POST":
        data = request.POST.copy()
        bulk_logs = data['bulk_log']
        bulk_types = data['bulk_type']

        if request.user.is_superuser:
            qs = KDPDownloadSaleLog.objects.order_by("-created_at").all()
            _filter = KDPDownloadSaleLogFilter(request=request, data=data, queryset=qs)

            for obj_sale_log in _filter.qs:
                if bulk_logs:
                    obj_sale_log.log = bulk_logs
                if bulk_types:
                    obj_sale_log.type = bulk_types
                obj_sale_log.save()
            return JsonResponse({"message": "success"})
        else:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@superuser_required
def export_csv_download_sale_log(request):
    return csv_export_csv_download_sale_log_with_filter(request)


@superuser_required
def bulk_delete_download_sale_log(request):
    if request.method == "POST":
        data = request.POST.copy()
        if request.user.is_superuser:
            qs = KDPDownloadSaleLog.objects.order_by("-created_at").all()
            _filter = KDPDownloadSaleLogFilter(request=request, data=data, queryset=qs)
            _filter.qs.delete()
            return JsonResponse({"message": "success"})
        else:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})
