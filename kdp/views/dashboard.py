from datetime import datetime
import json

import pandas
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, Q
from django.http import JsonResponse
from django.shortcuts import render

from kdp.models import KDPCache, KDPTeam, KDPSale, KDPCurrency, KDPPayment
from newmoon.decorators import superuser_required


@login_required
def sale_dashboard(request):
    return render(request, "kdp/dashboard/sale_dashboard.html")


@login_required
def product_dashboard(request):
    return render(request, 'kdp/dashboard/product_dashboard.html')


@login_required
def account_dashboard(request):
    return render(request, "kdp/dashboard/account_dashboard.html")


@login_required
def get_data_chart_royalty_listing(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        try:
            obj_cache_payment = KDPCache.objects.get(name__exact='chart_royalty')
            data_chart = json.loads(obj_cache_payment.cache)
            if request.user.is_superuser:
                if _team == 'admin':
                    return JsonResponse({"result": data_chart['admin'][_type]})
                else:
                    return JsonResponse({"result": data_chart[_team][_type]})
            elif request.user.role == 'leader':
                try:
                    obj_team = KDPTeam.objects.get(leader=request.user)
                    if _type == 'daily':
                        return JsonResponse({"result": data_chart[obj_team.name]['daily']})
                    elif _type == 'monthly':
                        return JsonResponse({"result": data_chart[obj_team.name]['monthly']})
                except:
                    return JsonResponse({"result": "failed"})
            else:
                return JsonResponse({"result": "failed"})
        except:
            return JsonResponse({"result": "failed"})
    elif 'range_date' in data:
        range_date = data['range_date'].split(',')
        if request.user.is_superuser:
            qs = KDPSale.objects.filter(ordered_at__range=(datetime.strptime(range_date[0], '%m/%d/%Y'),
                                                            datetime.strptime(range_date[1], '%m/%d/%Y')))
        elif request.user.role == 'leader':
            try:
                obj_team = KDPTeam.objects.get(leader=request.user)
                qs = KDPSale.objects.filter(ordered_at__range=(datetime.strptime(range_date[0], '%m/%d/%Y'),
                                                                datetime.strptime(range_date[1], '%m/%d/%Y')),
                                             kdp_account__team=obj_team)
            except:
                return JsonResponse({"result": "failed"})
        else:
            return JsonResponse({"result": "failed"})
        # Array Currency in Order
        currencies = KDPSale.objects.values('currency').annotate(total=Count('currency'))
        list_currency = {}
        for currency in currencies:
            obj_currency = KDPCurrency.objects.filter(currency__icontains=currency['currency']).first()
            list_currency[currency['currency']] = obj_currency.rate
        list_royalty = qs.values('ordered_at', 'currency', 'royalty', 'listing_price').order_by('ordered_at')
        data_order_royalty = [
            ['Ordered at', 'Listing', 'Royalty'],
        ]
        if not list_royalty:
            return JsonResponse({"result": "failed"})
        for item in list_royalty:
            item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
        df = pandas.DataFrame(list_royalty).get(['ordered_at', 'total_royalty_USD', 'listing_price'])
        total = df.groupby("ordered_at").sum().reset_index()
        products_list = total.values.tolist()

        for item in products_list:
            _data = []
            _data.append(item[0])
            _data.append(item[2])
            _data.append(item[1])
            data_order_royalty.append(_data)
        return JsonResponse({"result": data_order_royalty})


@login_required
def get_data_chart_sale_refund(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        try:
            obj_cache_payment = KDPCache.objects.get(name__exact='chart_sale')
            data_chart = json.loads(obj_cache_payment.cache)
            if request.user.is_superuser:
                if _team == 'admin':
                    return JsonResponse({"result": data_chart['admin'][_type]})
                else:
                    return JsonResponse({"result": data_chart[_team][_type]})
            elif request.user.role == 'leader' or request.user.role == 'rnd' or request.user.role == 'designer':
                try:
                    # obj_team = KDPTeam.objects.get(leader=request.user)
                    obj_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                    if _type == 'daily':
                        return JsonResponse({"result": data_chart[obj_team.name]['daily']})
                    elif _type == 'monthly':
                        return JsonResponse({"result": data_chart[obj_team.name]['monthly']})
                except:
                    return JsonResponse({"result": "failed"})
            else:
                return JsonResponse({"result": "failed"})
        except:
            return JsonResponse({"result": "failed"})
    elif 'range_date' in data:
        range_date = data['range_date'].split(',')
        if request.user.is_superuser:
            qs = KDPSale.objects.filter(ordered_at__range=(datetime.strptime(range_date[0], '%m/%d/%Y'),
                                                            datetime.strptime(range_date[1], '%m/%d/%Y')))
        elif request.user.role == 'leader' or request.user.role == 'rnd':
            try:
                # obj_team = KDPTeam.objects.get(leader=request.user)
                obj_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                qs = KDPSale.objects.filter(ordered_at__range=(datetime.strptime(range_date[0], '%m/%d/%Y'),
                                                                datetime.strptime(range_date[1], '%m/%d/%Y')),
                                             kdp_account__team=obj_team)
            except:
                return JsonResponse({"result": "failed"})
        else:
            return JsonResponse({"result": "failed"})

        list_sale_refund = qs.values('ordered_at').annotate(total_sold=Sum('units_sold'),
                                                            total_refund=Sum('units_refunded')).order_by('ordered_at')
        data_sales = [
            ['Ordered at', 'Sales', 'Refund'],
        ]
        try:
            df = pandas.DataFrame(list_sale_refund).get(['ordered_at', 'total_sold', 'total_refund'])
            total = df.groupby("ordered_at").sum().reset_index()
            products_list = total.values.tolist()
            for item in products_list:
                _data = []
                _data.append(item[0])
                _data.append(item[1])
                _data.append(item[2])
                data_sales.append(_data)
            return JsonResponse({"result": data_sales})
        except:
            return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_calender_sold(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _top = data['top']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name__exact='chart_calender_sold').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                if _team == 'admin':
                    return JsonResponse({"result": data_chart['admin'][_top][_type]})
                else:
                    return JsonResponse({"result": data_chart[_team][_top][_type]})
            try:
                obj_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                if request.user.role == "rnd" or request.user.role == 'designer':
                    result = handle_chart_product_tag(data_chart[obj_team.name][_top][_type], 4)
                else:
                    result = data_chart[obj_team.name][_top][_type]
                return JsonResponse({"result": result})
            except:
                return JsonResponse({"result": "failed"})
        return JsonResponse({"result": "failed"})
    return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_payment(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        try:
            obj_cache_payment = KDPCache.objects.get(name__exact='chart_payment')
            data_chart = json.loads(obj_cache_payment.cache)
            if request.user.is_superuser:
                if _team == 'admin':
                    return JsonResponse({"result": data_chart['admin'][_type]})
                else:
                    return JsonResponse({"result": data_chart[_team][_type]})
            elif request.user.role == 'leader':
                try:
                    obj_team = KDPTeam.objects.get(leader=request.user)
                    if _type == 'daily':
                        return JsonResponse({"result": data_chart[obj_team.name]['daily']})
                    elif _type == 'monthly':
                        return JsonResponse({"result": data_chart[obj_team.name]['monthly']})
                except:
                    return JsonResponse({"result": "failed"})
            else:
                return JsonResponse({"result": "failed"})
        except:
            return JsonResponse({"result": "failed"})
    elif 'range_date' in data:
        range_date = data['range_date'].split(',')
        if request.user.is_superuser:
            qs = KDPPayment.objects.filter(payment_date__range=(datetime.strptime(range_date[0], '%m/%d/%Y'),
                                                                datetime.strptime(range_date[1], '%m/%d/%Y')))
        elif request.user.role == 'leader':
            try:
                obj_team = KDPTeam.objects.get(leader=request.user)
                qs = KDPSale.objects.filter(payment_date__range=(datetime.strptime(range_date[0], '%m/%d/%Y'),
                                                                  datetime.strptime(range_date[1], '%m/%d/%Y')),
                                             kdp_account__team=obj_team)
            except:
                return JsonResponse({"result": "failed"})
        else:
            return JsonResponse({"result": "failed"})

        list_payment = qs.values('payment_date', 'status').annotate(total=Sum('payout_amount')).order_by('payment_date')
        try:
            data_chart = [["date", "paid", "pending", "failed"]]
            for item in list_payment:
                _data = []
                payment_date = item['payment_date']
                _payment = {'Paid': 0, 'Pending': 0, 'Failed': 0}
                for item2 in list_payment:
                    if payment_date == item2['payment_date']:
                        _payment[item2['status']] += item2['total']
                _data.append(payment_date.strftime('%m-%d-%Y'))
                _data.append(_payment.get('Paid'))
                _data.append(_payment.get('Pending'))
                _data.append(_payment.get('Failed'))
                data_chart.append(_data)

            data_dup = []
            for item in data_chart:
                if item not in data_dup:
                    data_dup.append(item)
            return JsonResponse({"result": data_dup})
        except:
            return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_market(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        try:
            obj_cache_payment = KDPCache.objects.get(name__exact='chart_market')
            data_chart = json.loads(obj_cache_payment.cache)
            if request.user.is_superuser:
                if _team == 'admin':
                    result = data_chart['admin'][_type]
                    list_chart_royalty = handle_chart_product_tag(result, 1)
                    list_chart_units = handle_chart_product_tag(result, 2)
                    return JsonResponse({"result": result,
                                         "royalty": list_chart_royalty,
                                         "units": list_chart_units,
                                         })
                else:
                    result = data_chart[_team][_type]
                    list_chart_royalty = handle_chart_product_tag(result, 1)
                    list_chart_units = handle_chart_product_tag(result, 2)
                    return JsonResponse({"result": result,
                                         "royalty": list_chart_royalty,
                                         "units": list_chart_units,
                                         })
            elif request.user.role == 'leader' or request.user.role == 'rnd' or request.user.role == 'designer':
                try:
                    obj_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                    result = data_chart[obj_team.name][_type]
                    if request.user.role == "rnd":
                        list_chart_royalty = ""
                        list_chart_units = handle_chart_product_tag(result, 2)
                        result = list_chart_units
                        # result = handle_chart_product_tag(data_chart[obj_team.name][_type], 2)
                    else:
                        list_chart_royalty = handle_chart_product_tag(result, 1)
                        list_chart_units = handle_chart_product_tag(result, 2)
                    return JsonResponse({"result": result,
                                         "royalty": list_chart_royalty,
                                         "units": list_chart_units,
                                         })
                except Exception as e:
                    return JsonResponse({"result": "failed"})
            else:
                return JsonResponse({"result": "failed"})
        except:
            return JsonResponse({"result": "failed"})
    return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_product_tag(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name__exact='chart_product_tag').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                if _team == 'admin':
                    result = data_chart['admin'][_type]
                    list_chart_royalty = handle_chart_product_tag(result, 1)
                    list_chart_units = handle_chart_product_tag(result, 2)
                    return JsonResponse({"result": result,
                                         "royalty": list_chart_royalty,
                                         "units": list_chart_units})
                else:
                    result = data_chart[_team][_type]
                    list_chart_royalty = handle_chart_product_tag(result, 1)
                    list_chart_units = handle_chart_product_tag(result, 2)
                    return JsonResponse({"result": result,
                                         "royalty": list_chart_royalty,
                                         "units": list_chart_units
                                         })
            elif request.user.role == 'leader' or request.user.role == 'rnd' or request.user.role == 'designer':
                try:
                    obj_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                    if request.user.role == "rnd":
                        result = handle_chart_product_tag(data_chart[obj_team.name][_type], 2)
                        return JsonResponse({"result": result,
                                             "royalty": "",
                                             "units": result
                                             })
                    else:
                        result = data_chart[obj_team.name][_type]
                        list_chart_royalty = handle_chart_product_tag(result, 1)
                        list_chart_units = handle_chart_product_tag(result, 2)
                        return JsonResponse({"result": result,
                                             "royalty": list_chart_royalty,
                                             "units": list_chart_units
                                             })
                except:
                    return JsonResponse({"result": "failed"})
        return JsonResponse({"result": "failed"})
    return JsonResponse({"result": "failed"})


def handle_chart_product_tag(list_chart, index):
    _list = []
    for i in range(0, len(list_chart)):
        _data = []
        for j in range(0, len(list_chart[i])):
            if not j == index:
                _data.append(list_chart[i][j])
        _list.append(_data)
    return _list


@login_required
def get_data_chart_sale_and_royalty(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name__exact='chart_sale_and_royalty').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                if _team == 'admin':
                    result = data_chart['admin'][_type]
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[_team][_type]
                    return JsonResponse({"result": result})
            elif request.user.role == 'leader' or request.user.role == 'rnd' or request.user.role == 'designer':
                try:
                    obj_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                    if request.user.role == "rnd":
                        result = data_chart[obj_team.name][_type]
                        return JsonResponse({"result": result})
                    else:
                        result = data_chart[obj_team.name][_type]
                        return JsonResponse({"result": result})
                except:
                    return JsonResponse({"result": "failed"})
        return JsonResponse({"result": "failed"})
    return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_payment_v2(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='chart_payment_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                result = data_chart[_team][_type]
                return JsonResponse({"result": result})
            elif request.user.role == 'leader':
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                result = data_chart[team.name][_type]
                return JsonResponse({"result": result})
            else:
                return JsonResponse({"result": "failed"})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_sale_refund_royalty_v2(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='chart_sale_refund_royalty_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                result = data_chart[_team][_type]
                return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                if request.user.role == 'leader':
                    result = data_chart[team.name][_type]
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[team.name][_type]
                    del result['data'][2]
                    result['royalty'] = 0
                    return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_market_v2(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='chart_market_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                result = data_chart[_team][_type]
                return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                if request.user.role == 'leader':
                    result = data_chart[team.name][_type]
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[team.name][_type]
                    result['data']['royalty'] = [0]
                    result['royalty'] = 0
                    return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_product_type_v2(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='chart_product_type_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                if _team == 'all_team':
                    result = data_chart['all_team'][_type]
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[_team][_type]
                    return JsonResponse({"result": result})
            elif request.user.role == 'leader':
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                result = data_chart[team.name][_type]
                return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                result = data_chart[team.name][_type]
                result['data']['royalty'] = [0]
                result['royalty'] = 0
                return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_account_status_v2(request):
    data = request.GET.copy()
    if 'team' in data:
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='chart_account_status_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                if _team == 'all_team':
                    result = data_chart['all_team']
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[_team]
                    return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                if request.user.role == 'leader':
                    result = data_chart[team.name]
                    return JsonResponse({"result": result})
                else:
                    return JsonResponse({"result": "failed"})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_account_mail_status_v2(request):
    data = request.GET.copy()
    if 'team' in data:
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='chart_account_mail_status_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                if _team == 'all_team':
                    result = data_chart['all_team']
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[_team]
                    return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                if request.user.role == 'leader':
                    result = data_chart[team.name]
                    return JsonResponse({"result": result})
                else:
                    return JsonResponse({"result": "failed"})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_account_mail_scan_status_v2(request):
    data = request.GET.copy()
    if 'team' in data:
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='chart_account_mail_scan_status_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                if _team == 'all_team':
                    result = data_chart['all_team']
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[_team]
                    return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                if request.user.role == 'leader':
                    result = data_chart[team.name]
                    return JsonResponse({"result": result})
                else:
                    return JsonResponse({"result": "failed"})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_table_best_selling_v2(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='table_best_selling_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                result = data_chart[_team][_type]
                return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                if request.user.role == 'leader':
                    result = data_chart[team.name][_type]
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[team.name][_type]
                    for item in result:
                        item['total_royalty_USD'] = '0'
                    return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_table_new_live_products_v2(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='table_new_live_products_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                result = data_chart[_team][_type]
                return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                if request.user.role == 'leader':
                    result = data_chart[team.name][_type]
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[team.name][_type]
                    for item in result:
                        item['total_royalty_USD'] = '0'
                    return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_table_top_product_v2(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='table_top_product_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                result = data_chart[_team][_type]
                return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                if request.user.role == 'leader':
                    result = data_chart[team.name][_type]
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[team.name][_type]
                    for item in result['live']:
                        item['total_royalty_USD'] = '0'
                    for item in result['draft']:
                        item['total_royalty_USD'] = '0'
                    for item in result['blocked']:
                        item['total_royalty_USD'] = '0'
                    return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@superuser_required
def get_data_chart_all_sale_v2(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        obj_cache = KDPCache.objects.filter(name='chart_sale_all_team_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            result = data_chart[_type]
            return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_general_units_sold_v2(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='chart_general_product_status_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                result = data_chart[_team][_type]
                return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                if request.user.role == 'leader':
                    result = data_chart[team.name][_type]
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[team.name][_type]
                    del result['data'][3]
                    del result['data'][2]
                    return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_product_tags_v2(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='chart_product_tags_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                if _team == 'all_team':
                    result = data_chart['all_team'][_type]
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[_team][_type]
                    return JsonResponse({"result": result})
            elif request.user.role == 'leader':
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                result = data_chart[team.name][_type]
                return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                result = data_chart[team.name][_type]
                result['data']['royalty'] = [0]
                result['royalty'] = 0
                return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_book_type_v2(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='chart_book_type_v2').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                if _team == 'all_team':
                    result = data_chart['all_team'][_type]
                    return JsonResponse({"result": result})
                else:
                    result = data_chart[_team][_type]
                    return JsonResponse({"result": result})
            elif request.user.role == 'leader':
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                result = data_chart[team.name][_type]
                return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                result = data_chart[team.name][_type]
                result['data']['royalty'] = [0]
                result['royalty'] = 0
                return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_product_type_publishing(request):
    data = request.GET.copy()
    if "type" in data:
        _type = data["type"]
        _team = data["team"]
        obj_cache = KDPCache.objects.filter(
            name="chart_product_type_publishing"
        ).first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                result = data_chart[_team][_type]
                return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(
                    Q(leader=request.user) | Q(assigned_users=request.user)
                ).first()
                result = data_chart[team.name][_type]
                return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})


@login_required
def get_data_chart_publishing(request):
    data = request.GET.copy()
    print("Hello")
    if "type" in data:
        _type = data["type"]
        _team = data["team"]
        obj_cache = KDPCache.objects.filter(name="chart_publishing_status").first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            if request.user.is_superuser:
                result = data_chart[_team][_type]
                return JsonResponse({"result": result})
            else:
                team = KDPTeam.objects.filter(
                    Q(leader=request.user) | Q(assigned_users=request.user)
                ).first()
                result = data_chart[team.name][_type]
                return JsonResponse({"result": result})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})
