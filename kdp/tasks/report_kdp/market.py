import json
from datetime import date

import pandas
from django.db.models import Sum

from newmoon.celery import app
from newmoon.utils import send_noti_telegram
from kdp.models import KDPTeam, KDPCache, KDPSale
from kdp.tasks.kdp_chart import get_currency_model
from .payment import drop_down_date


@app.task(name="chart_market", queue="hard")
def chart_market():
    try:
        _date = drop_down_date()
        data_json = {'all_team': {
            '2_weeks': handle_chart_market('all_team', _date.get('2_weeks'), _date.get('today')),
            'last_30_days': handle_chart_market('all_team', _date.get('30_days'), _date.get('today')),
            'this_month': handle_chart_market('all_team', _date.get('this_month'), _date.get('today')),
            'last_month': handle_chart_market('all_team', _date.get('last_month'), _date.get('last_day_of_prev_month')),
            '3_months': handle_chart_market('all_team', _date.get('start_3_months'), _date.get('last_day_of_prev_month')),
            '6_months': handle_chart_market('all_team', _date.get('start_6_months'), _date.get('last_day_of_prev_month')),
            '12_months': handle_chart_market('all_team', _date.get('start_12_months'), _date.get('last_day_of_prev_month')),
            # 'all_time': handle_chart_market('all_team', all_time=True),
        }}

        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                '2_weeks': handle_chart_market(team, _date.get('2_weeks'), _date.get('today')),
                'last_30_days': handle_chart_market(team, _date.get('30_days'), _date.get('today')),
                'this_month': handle_chart_market(team, _date.get('this_month'), _date.get('today')),
                'last_month': handle_chart_market(team, _date.get('last_month'), _date.get('last_day_of_prev_month')),
                '3_months': handle_chart_market(team, _date.get('start_3_months'), _date.get('last_day_of_prev_month')),
                '6_months': handle_chart_market(team, _date.get('start_6_months'), _date.get('last_day_of_prev_month')),
                '12_months': handle_chart_market(team, _date.get('start_12_months'),
                                                 _date.get('last_day_of_prev_month')),
                # 'all_time': handle_chart_market(team, all_time=True),
            }
        data_cache = json.dumps(data_json)
        try:
            obj, created = KDPCache.objects.update_or_create(name='chart_market_v2',
                                                             defaults={'name': 'chart_market_v2',
                                                                       'cache': data_cache, 'updated': date.today()}, )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Market V2 - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating Chart Market V2 - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Market V2 - FAILED - {ex}")


def handle_chart_market(team, start_date='', end_date='', all_time=False):
    obj_all_order = KDPSale.objects.all().order_by('ordered_at')
    data_labels = []
    data_units = []
    data_royalty = []
    total_units = 0
    total_royalty = float(0)
    list_currency = get_currency_model(KDPSale)
    if team == 'all_team':
        if all_time:
            list_order = obj_all_order.values('marketplace', 'currency').annotate(total_units_sold=Sum('units_sold'),
                                                                                  total_royalty=Sum('royalty'))
            for item in list_order:
                item['total_royalty_USD'] = round(item['total_royalty'] / list_currency.get(item['currency']), 2)
        else:
            list_order = obj_all_order.filter(ordered_at__range=(start_date, end_date)).values('marketplace',
                                                                                               'currency').annotate(
                total_units_sold=Sum('units_sold'), total_royalty=Sum('royalty'))
            for item in list_order:
                item['total_royalty_USD'] = round(item['total_royalty'] / list_currency.get(item['currency']), 2)
    else:
        if all_time:
            list_order = obj_all_order.filter(kdp_account__team=team).values('marketplace', 'currency').annotate(
                total_units_sold=Sum('units_sold'), total_royalty=Sum('royalty'))
            for item in list_order:
                item['total_royalty_USD'] = round(item['total_royalty'] / list_currency.get(item['currency']), 2)

        else:
            list_order = obj_all_order.filter(kdp_account__team=team, ordered_at__range=(start_date, end_date)).values(
                'marketplace', 'currency').annotate(total_units_sold=Sum('units_sold'), total_royalty=Sum('royalty'))
            for item in list_order:
                item['total_royalty_USD'] = round(item['total_royalty'] / list_currency.get(item['currency']), 2)

    if not list_order:
        return {'data': {'units': [0], 'royalty': [0], }, 'labels': ['0'], 'units': 0, 'royalty': 0, }
    else:
        # Handle
        df = pandas.DataFrame(list_order).get(['marketplace', 'total_units_sold', 'total_royalty_USD'])
        result = (
            df.groupby(["marketplace"], sort=False)
            .sum()
            .reset_index()
            .to_dict("records")
        )
        for item in result:
            data_labels.append(item['marketplace'])
            if not item.get('total_units_sold'):
                data_units.append(0)
            else:
                data_units.append(round(item.get('total_units_sold'), 2))
                total_units += item.get('total_units_sold')
            if not item.get('total_royalty_USD'):
                data_royalty.append(0)
            else:
                data_royalty.append(round(item.get('total_royalty_USD'), 2))
                total_royalty += item.get('total_royalty_USD')
        return {'data': {'units': data_units, 'royalty': data_royalty, }, 'labels': data_labels,
                'units': round(total_units, 2), 'royalty': round(total_royalty, 2), }
