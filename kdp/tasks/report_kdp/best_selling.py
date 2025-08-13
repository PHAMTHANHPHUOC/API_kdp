import json
from datetime import date

import pandas
from django.db.models import Sum

from newmoon.celery import app
from newmoon.utils import send_noti_telegram
from kdp.models import KDPTeam, KDPCache, KDPSale
from kdp.tasks.kdp_chart import get_currency_model
from .payment import drop_down_date


@app.task(name="table_best_selling", queue="hard")
def table_best_selling():
    try:
        _date = drop_down_date()
        data_json = {'all_team': {
            '2_weeks': handle_table_best_selling('all_team', _date.get('2_weeks'), _date.get('today')),
            'last_30_days': handle_table_best_selling('all_team', _date.get('30_days'), _date.get('today')),
            'this_month': handle_table_best_selling('all_team', _date.get('this_month'), _date.get('today')),
            'last_month': handle_table_best_selling('all_team', _date.get('last_month'),
                                                    _date.get('last_day_of_prev_month')),
            '3_months': handle_table_best_selling('all_team', _date.get('start_3_months'),
                                                  _date.get('last_day_of_prev_month')),
            '6_months': handle_table_best_selling('all_team', _date.get('start_6_months'),
                                                  _date.get('last_day_of_prev_month')),
            '12_months': handle_table_best_selling('all_team', _date.get('start_12_months'),
                                                   _date.get('last_day_of_prev_month')),
            # 'all_time': handle_table_best_selling('all_team', all_time=True),
        }}

        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                '2_weeks': handle_table_best_selling(team, _date.get('2_weeks'), _date.get('today')),
                'last_30_days': handle_table_best_selling(team, _date.get('30_days'), _date.get('today')),
                'this_month': handle_table_best_selling(team, _date.get('this_month'), _date.get('today')),
                'last_month': handle_table_best_selling(team, _date.get('last_month'), _date.get('last_day_of_prev_month')),
                '3_months': handle_table_best_selling(team, _date.get('start_3_months'),
                                                      _date.get('last_day_of_prev_month')),
                '6_months': handle_table_best_selling(team, _date.get('start_6_months'),
                                                      _date.get('last_day_of_prev_month')),
                '12_months': handle_table_best_selling(team, _date.get('start_12_months'),
                                                       _date.get('last_day_of_prev_month')),
                # 'all_time': handle_table_best_selling(team, all_time=True),
            }
        data_cache = json.dumps(data_json)
        try:
            obj, created = KDPCache.objects.update_or_create(
                name='table_best_selling_v2',
                defaults={'name': 'table_best_selling_v2', 'cache': data_cache, 'updated': date.today()},
            )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Table Best Selling V2 - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating ChartTable Best Selling V2 - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Table Best Selling V2 - FAILED - {ex}")


def handle_table_best_selling(team, start_date='', end_date='', all_time=False):
    obj_all_order = KDPSale.objects.all().filter(kdp_product_publish__status='Live').order_by('ordered_at')
    list_currency = get_currency_model(KDPSale)
    if team == 'all_team':
        if all_time:
            list_order = obj_all_order.values('kdp_product_publish__image_url',
                                              'kdp_product_publish__title',
                                              'kdp_product_publish__asin',
                                              'kdp_product_publish__publish_date',
                                              'currency',
                                              'kdp_account__team__name',
                                              'royalty').annotate(total=Sum('units_sold'))
            for item in list_order:
                item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
        else:
            list_order = obj_all_order.filter(ordered_at__range=(start_date, end_date)) \
                .values('kdp_product_publish__image_url',
                        'kdp_product_publish__title',
                        'kdp_product_publish__asin',
                        'kdp_product_publish__publish_date',
                        'currency',
                        'kdp_account__team__name',
                        'royalty').annotate(total=Sum('units_sold'))
            for item in list_order:
                item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
    else:
        if all_time:
            list_order = obj_all_order.filter(kdp_account__team=team) \
                .values('kdp_product_publish__image_url',
                        'kdp_product_publish__title',
                        'kdp_product_publish__asin',
                        'kdp_product_publish__publish_date',
                        'currency',
                        'kdp_account__team__name',
                        'royalty').annotate(total=Sum('units_sold'))
            for item in list_order:
                item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)

        else:
            list_order = obj_all_order.filter(kdp_account__team=team, ordered_at__range=(start_date, end_date)) \
                .values('kdp_product_publish__image_url',
                        'kdp_product_publish__title',
                        'kdp_product_publish__asin',
                        'kdp_product_publish__publish_date',
                        'currency',
                        'kdp_account__team__name',
                        'royalty').annotate(total=Sum('units_sold'))
            for item in list_order:
                item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)

    if list_order:
        df = pandas.DataFrame(list_order).get(
            ['kdp_product_publish__image_url', 'kdp_product_publish__title', 'kdp_product_publish__asin', 'kdp_product_publish__publish_date', 'total',
             'total_royalty_USD', 'kdp_account__team__name'])
        df['kdp_product_publish__publish_date'] = pandas.to_datetime(df['kdp_product_publish__publish_date'], errors='coerce')
        result = (
            df.groupby(
                [
                    "kdp_product_publish__image_url",
                    "kdp_product_publish__title",
                    "kdp_product_publish__asin",
                    "kdp_account__team__name",
                    df["kdp_product_publish__publish_date"].dt.strftime("%B %d, %Y"),
                ]
            )[["total", "total_royalty_USD"]]
            .sum()
            .nlargest(n=100, columns=["total"])
            .reset_index()
            .to_dict("records")
        )
        for item in result:
            # print(type(item))
            last_order_date = KDPSale.objects.filter(kdp_product_publish__asin=item['kdp_product_publish__asin']).order_by('-ordered_at').first()
            item['last_order_date'] = last_order_date.ordered_at.strftime('%B %d, %Y')
            for key, value in item.items():
                if key == 'kdp_product_publish__image_url':
                    item[key] = str(value).replace('http://images.amazon.com', 'https://images-na.ssl-images-amazon.com')
                if key == 'total_royalty_USD':
                    item[key] = round(value, 2)
        return result
    else:
        return [{
            'kdp_product_publish__image_url': '0',
            'kdp_product_publish__title': '0',
            'kdp_product_publish__asin': '0',
            'last_order_date': '0',
            'kdp_account__team__name': '0',
            'kdp_product_publish__publish_date': '0',
            'total': '0',
            'total_royalty_USD': '0'
        }]
