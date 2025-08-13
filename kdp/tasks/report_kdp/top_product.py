import json
from datetime import date

import pandas
from django.db.models import Sum

from newmoon.celery import app
from newmoon.utils import send_noti_telegram
from kdp.models import KDPCache, KDPSale, KDPTeam
from kdp.tasks.kdp_chart import get_currency_model
from .payment import drop_down_date


@app.task(name="table_top_product", queue="hard")
def table_top_product():
    try:
        _date = drop_down_date()
        data_json = {
            'all_team': {
                '2_weeks': {
                    'live': handle_table_top_product('all_team', 'Live',  _date.get('2_weeks'), _date.get('today')),
                    'blocked': handle_table_top_product('all_team', 'Blocked', _date.get('2_weeks'), _date.get('today')),
                    'draft': handle_table_top_product('all_team', 'Draft', _date.get('2_weeks'), _date.get('today')),
                },
                'last_30_days': {
                    'live': handle_table_top_product('all_team', 'Live', _date.get('30_days'), _date.get('today')),
                    'blocked': handle_table_top_product('all_team', 'Blocked', _date.get('30_days'), _date.get('today')),
                    'draft': handle_table_top_product('all_team', 'Draft', _date.get('30_days'), _date.get('today')),
                },
                'this_month': {
                    'live': handle_table_top_product('all_team', 'Live',  _date.get('this_month'), _date.get('today')),
                    'blocked': handle_table_top_product('all_team', 'Blocked', _date.get('this_month'), _date.get('today')),
                    'draft': handle_table_top_product('all_team', 'Draft', _date.get('this_month'), _date.get('today')),
                },
                'last_month': {
                    'live': handle_table_top_product('all_team', 'Live',  _date.get('last_month'), _date.get('last_day_of_prev_month')),
                    'blocked': handle_table_top_product('all_team', 'Blocked', _date.get('last_month'), _date.get('last_day_of_prev_month')),
                    'draft': handle_table_top_product('all_team', 'Draft', _date.get('last_month'), _date.get('last_day_of_prev_month')),
                },
                '3_months': {
                    'live': handle_table_top_product('all_team', 'Live',  _date.get('start_3_months'), _date.get('last_day_of_prev_month')),
                    'blocked': handle_table_top_product('all_team', 'Blocked', _date.get('start_3_months'), _date.get('last_day_of_prev_month')),
                    'draft': handle_table_top_product('all_team', 'Draft', _date.get('start_3_months'), _date.get('last_day_of_prev_month')),
                },
                '6_months': {
                    'live': handle_table_top_product('all_team', 'Live',  _date.get('start_6_months'), _date.get('last_day_of_prev_month')),
                    'blocked': handle_table_top_product('all_team', 'Blocked', _date.get('start_6_months'), _date.get('last_day_of_prev_month')),
                    'draft': handle_table_top_product('all_team', 'Draft', _date.get('start_6_months'), _date.get('last_day_of_prev_month')),
                },
                '12_months': {
                    'live': handle_table_top_product('all_team', 'Live',  _date.get('start_12_months'), _date.get('last_day_of_prev_month')),
                    'blocked': handle_table_top_product('all_team', 'Blocked', _date.get('start_12_months'), _date.get('last_day_of_prev_month')),
                    'draft': handle_table_top_product('all_team', 'Draft', _date.get('start_12_months'), _date.get('last_day_of_prev_month')),
                },
            }
        }
        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                '2_weeks': {
                    'live': handle_table_top_product(team, 'Live', _date.get('2_weeks'), _date.get('today')),
                    'blocked': handle_table_top_product(team, 'Blocked', _date.get('2_weeks'), _date.get('today')),
                    'draft': handle_table_top_product(team, 'Draft', _date.get('2_weeks'), _date.get('today')),
                   },
                'last_30_days': {
                    'live': handle_table_top_product(team, 'Live', _date.get('30_days'), _date.get('today')),
                    'blocked': handle_table_top_product(team, 'Blocked', _date.get('30_days'), _date.get('today')),
                    'draft': handle_table_top_product(team, 'Draft', _date.get('30_days'), _date.get('today')),
                },
                'this_month': {
                    'live': handle_table_top_product(team, 'Live', _date.get('this_month'), _date.get('today')),
                    'blocked': handle_table_top_product(team, 'Blocked', _date.get('this_month'), _date.get('today')),
                    'draft': handle_table_top_product(team, 'Draft', _date.get('this_month'), _date.get('today')),
                },
                'last_month': {
                    'live': handle_table_top_product(team, 'Live', _date.get('last_month'), _date.get('last_day_of_prev_month')),
                    'blocked': handle_table_top_product(team, 'Blocked', _date.get('last_month'), _date.get('last_day_of_prev_month')),
                    'draft': handle_table_top_product(team, 'Draft', _date.get('last_month'), _date.get('last_day_of_prev_month')),
                },
                '3_months': {
                    'live': handle_table_top_product(team, 'Live', _date.get('start_3_months'), _date.get('last_day_of_prev_month')),
                    'blocked': handle_table_top_product(team, 'Blocked', _date.get('start_3_months'), _date.get('last_day_of_prev_month')),
                    'draft': handle_table_top_product(team, 'Draft', _date.get('start_3_months'), _date.get('last_day_of_prev_month')),
                },
                '6_months': {
                    'live': handle_table_top_product(team, 'Live', _date.get('start_6_months'), _date.get('last_day_of_prev_month')),
                    'blocked': handle_table_top_product(team, 'Blocked', _date.get('start_6_months'), _date.get('last_day_of_prev_month')),
                    'draft': handle_table_top_product(team, 'Draft', _date.get('start_6_months'), _date.get('last_day_of_prev_month')),
                },
                '12_months': {
                    'live': handle_table_top_product(team, 'Live', _date.get('start_12_months'), _date.get('last_day_of_prev_month')),
                    'blocked': handle_table_top_product(team, 'Blocked', _date.get('start_12_months'), _date.get('last_day_of_prev_month')),
                    'draft': handle_table_top_product(team, 'Draft', _date.get('start_12_months'), _date.get('last_day_of_prev_month')),
                },
            }
        data_cache = json.dumps(data_json)
        try:
            obj, created = KDPCache.objects.update_or_create(name='table_top_product_v2',
                defaults={'name': 'table_top_product_v2', 'cache': data_cache, 'updated': date.today()}, )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Table Top Product V2 - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating ChartTable Top Product V2 - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Table Top Product V2 - FAILED - {ex}")


def handle_table_top_product(team, status, start_date='', end_date='', all_time=False):
    obj_all_order = KDPSale.objects.all().filter(kdp_product_publish__status=status).order_by('kdp_product_publish__publish_date')
    list_currency = get_currency_model(KDPSale)
    if team == 'all_team':
        if all_time:
            list_order = obj_all_order.values('kdp_product_publish__image_url', 'kdp_product_publish__title', 'kdp_product_publish__asin',
                                              'kdp_product_publish__publish_date', 'currency', 'royalty', 'kdp_product_publish__status',
                                              'kdp_account__team__name')\
                .annotate(total=Sum('units_sold'))
        else:
            list_order = obj_all_order.filter(kdp_product_publish__publish_date__range=(start_date, end_date),
                                              ordered_at__range=(start_date, end_date))\
                .values('kdp_product_publish__image_url', 'kdp_product_publish__title', 'kdp_product_publish__asin',
                        'kdp_product_publish__publish_date', 'currency', 'royalty', 'kdp_product_publish__status',
                        'kdp_account__team__name',)\
                .annotate(total=Sum('units_sold'))
    else:
        if all_time:
            list_order = obj_all_order.filter(kdp_account__team=team)\
                .values('kdp_product_publish__image_url', 'kdp_product_publish__title', 'kdp_product_publish__asin',
                        'kdp_product_publish__publish_date', 'currency', 'royalty', 'kdp_product_publish__status',
                        'kdp_account__team__name',)\
                .annotate(total=Sum('units_sold'))

        else:
            list_order = obj_all_order.filter(kdp_account__team=team,
                                              kdp_product_publish__publish_date__range=(start_date, end_date),
                                              ordered_at__range=(start_date, end_date))\
                .values('kdp_product_publish__image_url', 'kdp_product_publish__title', 'kdp_product_publish__asin',
                        'kdp_product_publish__publish_date', 'currency', 'royalty', 'kdp_product_publish__status',
                        'kdp_account__team__name',)\
                .annotate(total=Sum('units_sold'))
    # print(list_order)
    if list_order:
        for item in list_order:
            item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
        df = pandas.DataFrame(list_order).get(
            ['kdp_product_publish__image_url', 'kdp_product_publish__title', 'kdp_product_publish__asin', 'total',
             'total_royalty_USD', 'kdp_product_publish__status', 'kdp_account__team__name'])
        result = df.groupby(['kdp_product_publish__image_url',
                             'kdp_product_publish__title',
                             'kdp_product_publish__asin',
                             'kdp_product_publish__status',
                             'kdp_account__team__name']).sum().nlargest(n=100, columns=['total']).reset_index().to_dict('records')
        for item in result:
            last_order_date = KDPSale.objects.filter(kdp_product_publish__asin=item['kdp_product_publish__asin']).order_by(
                '-ordered_at').first()
            if last_order_date:
                item['last_order_date'] = last_order_date.ordered_at.strftime('%B %d, %Y')
                if last_order_date.kdp_product_publish.publish_date:
                    item['kdp_product_publish__publish_date'] = last_order_date.kdp_product_publish.publish_date.strftime('%B %d, %Y')
                else:
                    item['kdp_product_publish__publish_date'] = ''
            else:
                item['last_order_date'] = ''
            for key, value in item.items():
                if key == 'kdp_product_publish__image_url':
                    item[key] = str(value).replace('http://images.amazon.com', 'https://images-na.ssl-images-amazon.com')
                if key == 'total_royalty_USD':
                    item[key] = round(value, 2)
        return result
    else:
        return [
            {'kdp_product_publish__image_url': '0',
             'kdp_product_publish__title': '0',
             'kdp_product_publish__asin': '0',
             'last_order_date': '0',
             'kdp_product_publish__publish_date': '0',
             'total': '0',
             'total_royalty_USD': '0',
             'kdp_product_publish__status': '0',
             'kdp_account__team__name': '0'}]
