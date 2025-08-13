import json

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render

from kdp.models import KDPCache, KDPTeam


@login_required
def report_publishing(request):
    return render(request, 'kdp/product_publish/report_publishing.html')


@login_required
def get_data_chart_used_date(request):
    data = request.GET.copy()
    if 'type' in data:
        _team = data['team']
        _type = data['type']
        obj_cache = KDPCache.objects.filter(name='chart_used_date').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            result = data_chart[_team][_type]
            return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})

@login_required
def get_data_chart_status_account(request):
    data = request.GET.copy()
    if 'type' in data:
        _team = data['team']
        _type = data['type']
        obj_cache = KDPCache.objects.filter(name='chart_status_account').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            result = data_chart[_team][_type]
            return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})
