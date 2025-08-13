import json

import pandas
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Q
from django.http import JsonResponse
from django.shortcuts import render
from django_tables2 import RequestConfig

from kdp.filters import KDPPersonalReportFilter
from kdp.models import KDPSale, KDPTeam, KDPCache
from kdp.tables import KDPPersonalReportTable
from kdp.tasks.kdp_chart import get_currency_model
from django.contrib.auth import get_user_model
from math import nan

User = get_user_model()


@login_required
def personal_report(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = (
            KDPSale.objects.select_related(
                "kdp_account", "kdp_account__team", "kdp_product_publish"
            )
            .prefetch_related("kdp_product_publish__related_users")
            .order_by("-ordered_at")
            .all()
        )
    elif request.user.role == 'leader':
        data['user_by'] = request.user.id
        user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
        qs = (
            KDPSale.objects.select_related(
                "kdp_account", "kdp_account__team", "kdp_product_publish"
            )
            .prefetch_related("kdp_product_publish__related_users")
            .filter(kdp_account__team=user_team)
            .order_by("-ordered_at")
        )
    else:
        data['user_by'] = request.user.id
        qs = (
            KDPSale.objects.select_related(
                "kdp_account", "kdp_account__team", "kdp_product_publish"
            )
            .prefetch_related("kdp_product_publish__related_users")
            .filter(kdp_product_publish__related_users=request.user)
            .order_by("-ordered_at")
        )
    _filter = KDPPersonalReportFilter(request=request, data=data, queryset=qs)
    table = KDPPersonalReportTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=30)
    obj_sum = _filter.qs.aggregate(total_units_sold=Sum('units_sold'))

    return render(
        request,
        'kdp/personal_report/personal_report.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
            'total_units_sold': obj_sum.get('total_units_sold', 0),
        },
    )


@login_required
def cal_chart_personal_report(request):
    if request.method == "POST":
        data = request.POST.copy()
        fullname = f'{request.user.first_name} {request.user.last_name}'
        username = f'{request.user.username}'
        position = f'{request.user.role}'
        user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
        team = f'{user_team}'
        if request.user.is_superuser:
            qs = KDPSale.objects.order_by("ordered_at").all()
        elif request.user.role == 'leader':
            data['user_by'] = request.user.id
            user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
            qs = KDPSale.objects.filter(kdp_account__team=user_team).order_by("ordered_at")
        else:
            data['user_by'] = request.user.id
            qs = KDPSale.objects.filter(kdp_product_publish__related_users=request.user).order_by("ordered_at")
        if data['related_user']:
            obj_user = User.objects.filter(username=data['related_user']).first()
            fullname = f'{obj_user.first_name} {obj_user.last_name}'
            username = f'{obj_user.username}'
            position = f'{obj_user.role}'
            user_team = KDPTeam.objects.filter(Q(leader=obj_user) | Q(assigned_users=obj_user)).first()
            team = f'{user_team}'
        _filter = KDPPersonalReportFilter(request=request, data=data, queryset=qs)

        list_currency = get_currency_model(KDPSale)

        list_order_all = _filter.qs \
            .values('ordered_at', 'units_sold', 'currency', 'royalty') \
            .annotate(total_units_sold_all=Sum('units_sold'))

        list_order_die = (
            _filter.qs.exclude(
                kdp_account__status="active", kdp_product_publish__status="live"
            )
            .exclude(kdp_account__status="closed", kdp_product_publish__status="live")
            .exclude(
                kdp_account__status="suspended", kdp_product_publish__status="live"
            )
            .values("ordered_at", "units_sold", "currency", "royalty")
            .annotate(total_units_sold_die=Sum("units_sold"))
        )

        list_order_live = (
            _filter.qs.filter(
                Q(kdp_account__status="active", kdp_product_publish__status="live")
                | Q(kdp_account__status="closed", kdp_product_publish__status="live")
                | Q(kdp_account__status="suspended", kdp_product_publish__status="live")
            )
            .values("ordered_at", "units_sold", "currency", "royalty")
            .annotate(total_units_sold_live=Sum("units_sold"))
        )

        format_date = '%m-%Y'
        data_labels = []
        data_sold_live = []
        data_royalty_live = []
        data_sold_die = []
        data_royalty_die = []
        data_sold_all = []
        data_royalty_all = []
        total_royalty = 0

        if list_order_live:
            for item in list_order_live:
                item['total_royalty_USD_live'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
        if list_order_die:
            for item in list_order_die:
                item['total_royalty_USD_die'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
        if list_order_all:
            for item in list_order_all:
                item['total_royalty_USD_all'] = round(item['royalty'] / list_currency.get(item['currency']), 2)

        if list_order_live and list_order_die:
            # LIVE
            df = pandas.DataFrame(list_order_live).get(
                ['ordered_at', 'total_units_sold_live', 'total_royalty_USD_live'])
            df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')
            result_live = df.groupby([df['ordered_at'].dt.strftime(format_date)], sort=False).sum().reset_index()

            # DIE
            df = pandas.DataFrame(list_order_die).get(
                ['ordered_at', 'total_units_sold_die', 'total_royalty_USD_die'])
            df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')
            result_die = df.groupby([df['ordered_at'].dt.strftime(format_date)], sort=False).sum().reset_index()

            # ALL
            df = pandas.DataFrame(list_order_all).get(
                ['ordered_at', 'total_units_sold_all', 'total_royalty_USD_all'])
            df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')
            result_all = df.groupby([df['ordered_at'].dt.strftime(format_date)], sort=False).sum().reset_index()

            _result = result_live.merge(result_die, how='outer', on='ordered_at').replace({nan: 0})
            result = result_all.merge(_result, how='outer', on='ordered_at').replace({nan: 0}).to_dict('records')
            # result = result_all.merge(result_live, how='outer').merge(result_die, how='outer').replace(
            #     {nan: 0}).to_dict('records')

            for item in result:
                data_labels.append(item['ordered_at'])
                data_sold_live.append(item['total_units_sold_live'])
                data_royalty_live.append(round(item['total_royalty_USD_live'], 2))
                data_sold_die.append(item['total_units_sold_die'])
                data_royalty_die.append(round(item['total_royalty_USD_die'], 2))
                data_sold_all.append(item['total_units_sold_all'])
                data_royalty_all.append(round(item['total_royalty_USD_all'], 2))
                total_royalty += round(item['total_royalty_USD_live'], 2) + round(item['total_royalty_USD_die'], 2)

        elif list_order_live and not list_order_die:

            # Handle
            df = pandas.DataFrame(list_order_live).get(
                ['ordered_at', 'total_units_sold_live', 'total_royalty_USD_live'])
            df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')
            result_live = df.groupby([df['ordered_at'].dt.strftime(format_date)],
                                     sort=False).sum().reset_index()

            # ALL
            df = pandas.DataFrame(list_order_all).get(
                ['ordered_at', 'total_units_sold_all', 'total_royalty_USD_all'])
            df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')
            result_all = df.groupby([df['ordered_at'].dt.strftime(format_date)], sort=False).sum().reset_index()

            result = result_all.merge(result_live, how='outer').replace({nan: 0}).to_dict('records')

            for item in result:
                data_labels.append(item['ordered_at'])
                data_sold_live.append(item['total_units_sold_live'])
                data_royalty_live.append(round(item['total_royalty_USD_live'], 2))
                data_sold_die.append(0)
                data_royalty_die.append(0)
                data_sold_all.append(item['total_units_sold_all'])
                data_royalty_all.append(round(item['total_royalty_USD_all'], 2))
                total_royalty += round(item['total_royalty_USD_live'], 2)

        elif not list_order_live and list_order_die:
            # Handle
            df = pandas.DataFrame(list_order_die).get(
                ['ordered_at', 'total_units_sold_die', 'total_royalty_USD_die'])
            df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')
            result_die = df.groupby([df['ordered_at'].dt.strftime(format_date)],
                                    sort=False).sum().reset_index()
            # ALL
            df = pandas.DataFrame(list_order_all).get(
                ['ordered_at', 'total_units_sold_all', 'total_royalty_USD_all'])
            df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')
            result_all = df.groupby([df['ordered_at'].dt.strftime(format_date)], sort=False).sum().reset_index()

            result = result_all.merge(result_die, how='outer').replace({nan: 0}).to_dict('records')

            for item in result:
                data_labels.append(item['ordered_at'])
                data_sold_live.append(0)
                data_royalty_live.append(0)
                data_sold_die.append(item['total_units_sold_die'])
                data_royalty_die.append(round(item['total_royalty_USD_die'], 2))
                data_sold_all.append(item['total_units_sold_all'])
                data_royalty_all.append(round(item['total_royalty_USD_all'], 2))
                total_royalty += round(item['total_royalty_USD_die'], 2)
        else:
            data_chart = (
                {'name': 'Sold Die', 'color': '#db2612', 'type': 'line', 'data': [0]},
                {'name': 'Sold Total', 'color': '#244c9c', 'type': 'line', 'data': [0]},
                {'name': 'Sold Total', 'color': '#244c9c', 'type': 'line', 'data': [0]},
                {'name': 'Royalty Die', 'color': '#ff9999', 'type': 'column', 'data': [0]},
                {'name': 'Royalty Total', 'color': '#244c9c', 'type': 'column', 'data': [0]},
                {'name': 'Royalty Total', 'color': '#244c9c', 'type': 'column', 'data': [0]},
            )
            return JsonResponse({"data_chart": data_chart,
                                 "labels": ['0'],
                                 "total_royalty": 0,
                                 "fullname": fullname,
                                 "username": username,
                                 "position": position,
                                 "team": team,
                                 })

        if request.user.is_superuser:
            data_chart = (
                {'name': 'Sold Die', 'color': '#db2612', 'type': 'line', 'data': data_sold_die},
                {'name': 'Sold Live', 'color': '#12c93d', 'type': 'line', 'data': data_sold_live},
                {'name': 'Sold Total', 'color': '#244c9c', 'type': 'line', 'data': data_sold_all},
                {'name': 'Royalty Die', 'color': '#ff9999', 'type': 'column', 'data': data_royalty_die},
                {'name': 'Royalty Live', 'color': '#4affe4', 'type': 'column', 'data': data_royalty_live},
                {'name': 'Royalty Total', 'color': '#244c9c', 'type': 'column', 'data': data_royalty_all},
            )
            return JsonResponse({"data_chart": data_chart,
                                 "labels": data_labels,
                                 "total_royalty": round(total_royalty, 2),
                                 "fullname": fullname,
                                 "username": username,
                                 "position": position,
                                 "team": team,
                                 })
        else:
            data_chart = (
                {'name': 'Sold Die', 'color': '#db2612', 'type': 'line', 'data': data_sold_die},
                {'name': 'Sold Live', 'color': '#12c93d', 'type': 'line', 'data': data_sold_live},
                {'name': 'Sold Total', 'color': '#244c9c', 'type': 'line', 'data': data_sold_all},
            )
            return JsonResponse({"data_chart": data_chart,
                                 "labels": data_labels,
                                 "total_royalty": 0,
                                 "fullname": fullname,
                                 "username": username,
                                 "position": position,
                                 "team": team,
                                 })
    else:
        return JsonResponse({"message": "failed"})


@login_required
def personal_report_admin(request):
    return render(request, 'kdp/personal_report/report_admin.html')


@login_required
def get_data_table_top_member(request):
    data = request.GET.copy()
    if 'type' in data:
        _type = data['type']
        _team = data['team']
        obj_cache = KDPCache.objects.filter(name='table_top_member').first()
        if obj_cache:
            data_chart = json.loads(obj_cache.cache)
            rnd = []
            designer = []
            indexer = []
            publisher = []
            result = data_chart[_team][_type]
            if request.user.is_superuser or request.user.role == 'leader':
                for item in result:
                    if item["kdp_product_publish__related_users__role"] == "rnd":
                        rnd.append(item)
                    elif item["kdp_product_publish__related_users__role"] == "designer":
                        designer.append(item)
                    elif item["kdp_product_publish__related_users__role"] == "indexer":
                        indexer.append(item)
                    elif (
                        item["kdp_product_publish__related_users__role"] == "publisher"
                    ):
                        publisher.append(item)
                return JsonResponse({"result": result,
                                     "table_rnd": rnd,
                                     "table_designer": designer,
                                     "table_indexer": indexer,
                                     "table_publisher": publisher,
                                     "update": obj_cache.updated.strftime('%m-%d-%Y')})
            else:
                for item in result:
                    item['total_royalty_USD'] = '0'
                    if item["kdp_product_publish__related_users__role"] == "rnd":
                        rnd.append(item)
                    elif item["kdp_product_publish__related_users__role"] == "designer":
                        designer.append(item)
                    elif item["kdp_product_publish__related_users__role"] == "indexer":
                        indexer.append(item)
                    elif (
                        item["kdp_product_publish__related_users__role"] == "publisher"
                    ):
                        publisher.append(item)
                return JsonResponse({"result": result,
                                     "table_rnd": rnd,
                                     "table_designer": designer,
                                     "table_indexer": indexer,
                                     "table_publisher": publisher,
                                     "update": obj_cache.updated.strftime('%m-%d-%Y')})
        else:
            return JsonResponse({"result": "failed"})
    else:
        return JsonResponse({"result": "failed"})
