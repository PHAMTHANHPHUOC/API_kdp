from datetime import date
import json
import pandas

from kdp.models import KDPTeam, KDPCache, KDPSale
from kdp.tasks.kdp_chart import get_currency_model
from newmoon.celery import app
from newmoon.utils import send_noti_telegram
from .payment import drop_down_date


@app.task(name="chart_sale_refund_royalty", queue="hard")
def chart_sale_refund_royalty():
    try:
        _date = drop_down_date()
        data_json = {'all_team': {
            '2_weeks': handle_chart_sale_refund_royalty('all_team', _date.get('2_weeks'), _date.get('today'),
                                                       everyday=True),
            'last_30_days': handle_chart_sale_refund_royalty('all_team',_date.get('30_days'), _date.get('today'), everyday=True),
            'this_month': handle_chart_sale_refund_royalty('all_team', _date.get('this_month'), _date.get('today'),
                                                           everyday=True),
            'last_month': handle_chart_sale_refund_royalty('all_team', _date.get('last_month'),
                                                           _date.get('last_day_of_prev_month'),
                                                           everyday=True),
            '3_months': handle_chart_sale_refund_royalty('all_team', _date.get('start_3_months'),
                                                         _date.get('last_day_of_prev_month')),
            '6_months': handle_chart_sale_refund_royalty('all_team', _date.get('start_6_months'),
                                                         _date.get('last_day_of_prev_month')),
            '12_months': handle_chart_sale_refund_royalty('all_team', _date.get('start_12_months'),
                                                          _date.get('last_day_of_prev_month')),
            # 'all_time': handle_chart_sale_refund_royalty('all_team', all_time=True),
        }}

        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                '2_weeks': handle_chart_sale_refund_royalty(team, _date.get('2_weeks'), _date.get('today'),
                                                           everyday=True),
                'last_30_days': handle_chart_sale_refund_royalty(team, _date.get('30_days'), _date.get('today'),
                                                                 everyday=True),
                'this_month': handle_chart_sale_refund_royalty(team, _date.get('this_month'), _date.get('today'),
                                                               everyday=True),
                'last_month': handle_chart_sale_refund_royalty(team, _date.get('last_month'),
                                                               _date.get('last_day_of_prev_month'),
                                                               everyday=True),
                '3_months': handle_chart_sale_refund_royalty(team, _date.get('start_3_months'),
                                                             _date.get('last_day_of_prev_month')),
                '6_months': handle_chart_sale_refund_royalty(team, _date.get('start_6_months'),
                                                             _date.get('last_day_of_prev_month')),
                '12_months': handle_chart_sale_refund_royalty(team, _date.get('start_12_months'),
                                                              _date.get('last_day_of_prev_month')),
                # 'all_time': handle_chart_sale_refund_royalty(team, all_time=True),
            }
        data_cache = json.dumps(data_json)
        try:
            obj, created = KDPCache.objects.update_or_create(
                name='chart_sale_refund_royalty_v2',
                defaults={'name': 'chart_sale_refund_royalty_v2', 'cache': data_cache, 'updated': date.today()},
            )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Sale Refund Royalty V2 - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating Chart Sale Refund Royalty V2 - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Sale Refund Royalty V2 - FAILED - {ex}")


def handle_chart_sale_refund_royalty(team, start_date='', end_date='', everyday=False, all_time=False):
    obj_all_order = KDPSale.objects.all().order_by('ordered_at')
    data_labels = []
    data_sold = []
    data_refund = []
    data_royalty = []
    total_sale = 0
    total_refund = 0
    total_royalty = float(0)
    list_currency = get_currency_model(KDPSale)
    if team == 'all_team':
        if all_time:
            list_order = obj_all_order.values('ordered_at', 'units_sold', 'units_refunded', 'currency', 'royalty')
            for item in list_order:
                item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
        else:
            list_order = obj_all_order.filter(ordered_at__range=(start_date, end_date)) \
                .values('ordered_at', 'units_sold', 'units_refunded', 'currency', 'royalty')
            for item in list_order:
                item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
    else:
        if all_time:
            list_order = obj_all_order.filter(kdp_account__team=team) \
                .values('ordered_at', 'units_sold', 'units_refunded', 'currency', 'royalty')
            for item in list_order:
                item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)

        else:
            list_order = obj_all_order.filter(kdp_account__team=team, ordered_at__range=(start_date, end_date)) \
                .values('ordered_at', 'units_sold', 'units_refunded', 'currency', 'royalty')
            for item in list_order:
                item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)

    if not list_order:
        return {
            'data': (
                {'name': 'Sold', 'color': '#2962FF', 'type': 'line', 'data': [0]},
                {'name': 'Refund', 'color': '#DC3544', 'type': 'line', 'data': [0]},
                {'name': 'Royalty', 'color': '#00d084', 'type': 'column', 'data': [0]},
            ),
            'labels': ['0'],
            'sold': 0,
            'refund': 0,
            'royalty': 0,
        }
    else:
        for item in list_order:
            item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)

        # Handle
        df = pandas.DataFrame(list_order).get(['ordered_at', 'units_sold', 'units_refunded', 'total_royalty_USD'])
        df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')
        
        if everyday:
            format_date = '%m-%d-%Y'
        else:
            format_date = '%m-%Y'
        
        result = df.groupby(df['ordered_at'].dt.strftime(format_date)).agg({
            'units_sold': 'sum',
            'units_refunded': 'sum',
            'total_royalty_USD': 'sum'
        }).reset_index().to_dict('records')
        
        for item in result:
            if item.get('ordered_at'):
                data_labels.append(item.get('ordered_at'))
            if not item.get('units_sold'):
                data_sold.append(0)
            else:
                data_sold.append(round(item.get('units_sold'), 2))
                total_sale += item.get('units_sold')

            if not item.get('units_refunded'):
                data_refund.append(0)
            else:
                data_refund.append(round(item.get('units_refunded'), 2))
                total_refund += item.get('units_refunded')

            if not item.get('total_royalty_USD'):
                data_royalty.append(0)
            else:
                data_royalty.append(round(item.get('total_royalty_USD'), 2))
                total_royalty += float(item.get('total_royalty_USD'))

        return {
            'data': (
                {'name': 'Sold', 'color': '#2962FF', 'type': 'line', 'data': data_sold},
                {'name': 'Refund', 'color': '#DC3544', 'type': 'line', 'data': data_refund},
                {'name': 'Royalty', 'color': '#00d084', 'type': 'column', 'data': data_royalty},
            ),
            'labels': data_labels,
            'sold': round(total_sale, 2),
            'refund': round(total_refund, 2),
            'royalty': round(total_royalty, 2),
        }
