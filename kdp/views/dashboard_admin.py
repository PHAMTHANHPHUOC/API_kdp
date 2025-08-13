import json

from django.http import JsonResponse
from django.shortcuts import render

from kdp.models import KDPCache
from newmoon.decorators import superuser_required


@superuser_required
def dashboard_admin(request):
    obj_cache_payment = KDPCache.objects.filter(name='chart_payment_all').first()
    data_payment = {'Paid': 0, 'Pending': 0, 'Failed': 0}
    if obj_cache_payment:
        cache_payment = json.loads(obj_cache_payment.cache)
        if 'Paid' in cache_payment:
            data_payment['Paid'] = cache_payment['Paid']
        if 'Pending' in cache_payment:
            data_payment['Pending'] = cache_payment['Pending']
        if 'Failed' in cache_payment:
            data_payment['Failed'] = cache_payment['Failed']

    return render(request, 'dashboard/dashboard_admin.html', {'payment': data_payment})


@superuser_required
def get_data_chart_payment_admin(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        try:
            obj_cache_payment = KDPCache.objects.filter(name__exact='chart_payment_admin').first()
            if obj_cache_payment:
                data_chart = json.loads(obj_cache_payment.cache)
                if _type == '0':
                    return JsonResponse({"result": data_chart['this_months']})
                elif _type == '3':
                    return JsonResponse({"result": data_chart['3_months']})
                elif _type == '6':
                    return JsonResponse({"result": data_chart['6_months']})
                elif _type == '12':
                    return JsonResponse({"result": data_chart['12_months']})
                else:
                    return JsonResponse({"result": "failed"})
            else:
                return JsonResponse({"result": "failed"})
        except:
            return JsonResponse({"result": "failed"})


@superuser_required
def get_data_chart_sale_admin(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        obj_cache = KDPCache.objects.filter(name__exact='chart_sale_admin').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            return JsonResponse({"result": data_chart[_type]})
    return JsonResponse({"result": "failed"})
