import json
from datetime import date, timedelta
from math import nan

import numpy as np
import pandas
from dateutil.relativedelta import relativedelta
from django.db.models import Sum, Q

from kdp.models import KDPProductPublish, KDPTeam, KDPCache, KDPSale
from kdp.tasks.kdp_chart import get_currency_model
from newmoon.celery import app
from newmoon.utils import send_noti_telegram


@app.task(name="table_report_personal", queue="hard")
def table_report_personal():
    try:
        send_noti_telegram(msg="Calculating Chart Table Personal Report - START")
        today = date.today()
        range_day_daily = (date.today() - timedelta(days=14)).isoformat()
        last_day_of_prev_month = today.replace(day=1) - timedelta(days=1)
        this_months = today.replace(day=1)
        last_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day)
        start_3_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(months=2)
        start_6_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(months=5)
        start_12_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(months=11)
        _date = {
            '2_weeks': range_day_daily,
            'this_month': this_months,
            'last_month': last_months,
            'start_3_months': start_3_months,
            'start_6_months': start_6_months,
            'start_12_months': start_12_months,
            'last_day_of_prev_month': last_day_of_prev_month,
            'today': today
        }
        # send_noti_telegram(msg="Calculating Chart Table Personal Report - Handle all team")
        data_json = {'all_team': {
            '2_weeks': handle_table_top_member('all_team', _date.get('2_weeks'), _date.get('today')),
            'this_month': handle_table_top_member('all_team', _date.get('this_month'), _date.get('today')),
            'last_month': handle_table_top_member('all_team', _date.get('last_month'),
                                                  _date.get('last_day_of_prev_month')),
            '3_months': handle_table_top_member('all_team', _date.get('start_3_months'),
                                                _date.get('last_day_of_prev_month')),
            '6_months': handle_table_top_member('all_team', _date.get('start_6_months'),
                                                _date.get('last_day_of_prev_month')),
            # '12_months': handle_table_top_member('all_team', _date.get('start_12_months'),
            #                                      _date.get('last_day_of_prev_month')),
            # 'all_time': handle_table_top_member('all_team', all_time=True),
        }}
        # send_noti_telegram(msg="Calculating Chart Table Personal Report - Handle any team")
        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                '2_weeks': handle_table_top_member(team, _date.get('2_weeks'), _date.get('today')),
                'this_month': handle_table_top_member(team, _date.get('this_month'), _date.get('today')),
                'last_month': handle_table_top_member(team, _date.get('last_month'),
                                                      _date.get('last_day_of_prev_month')),
                '3_months': handle_table_top_member(team, _date.get('start_3_months'),
                                                    _date.get('last_day_of_prev_month')),
                '6_months': handle_table_top_member(team, _date.get('start_6_months'),
                                                    _date.get('last_day_of_prev_month')),
                # '12_months': handle_table_top_member(team, _date.get('start_12_months'),
                #                                      _date.get('last_day_of_prev_month')),
                # 'all_time': handle_table_top_member(team, all_time=True),
            }
        data_cache = json.dumps(data_json)
        # send_noti_telegram(msg="Calculating Chart Table Personal Report - save")
        try:
            obj, created = KDPCache.objects.update_or_create(
                name='table_top_member',
                defaults={'name': 'table_top_member', 'cache': data_cache, 'updated': date.today()},
            )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Table Personal Report - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating Chart Table Personal Report - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Table Personal Report - FAILED - {ex}")


def handle_table_top_member(team, start_date='', end_date='', all_time=False):
    try:
        list_user = KDPProductPublish.objects.all().values_list('related_users__id').distinct().exclude(related_users__isnull=True)
        obj_all_order = KDPSale.objects.all().filter(kdp_product_publish__related_users__in=list_user).order_by('ordered_at')
        list_currency = get_currency_model(KDPSale)
        if team == 'all_team':
            if all_time:
                list_order = obj_all_order
            else:
                list_order = obj_all_order.filter(ordered_at__range=(start_date, end_date))
        else:
            list_user = team.assigned_users.all().values_list('id')
            _user = []
            for item in list_user:
                _user.append(item[0])
            _user.append(team.leader.id)
            if all_time:
                list_order = obj_all_order.filter(kdp_product_publish__related_users__in=_user)
            else:
                list_order = obj_all_order.filter(kdp_product_publish__related_users__in=_user,
                                                  ordered_at__range=(start_date, end_date))

        if list_order:
            # Handle table total-US + Total Royalty
            list_order1 = list_order.values('kdp_product_publish__related_users__username',
                                            'kdp_product_publish__related_users__role',
                                            'currency',
                                            'royalty',
                                            'kdp_product_publish__status') \
                .annotate(total_units=Sum('units_sold'))
            for item in list_order1:
                item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
            df = pandas.DataFrame(list_order1).get(['kdp_product_publish__related_users__username',
                                                    'kdp_product_publish__related_users__role',
                                                    'total_units',
                                                    'total_royalty_USD',
                                                    'kdp_product_publish__status'])
            result_1 = df.groupby(['kdp_product_publish__related_users__username',
                                   'kdp_product_publish__related_users__role']).sum().reset_index()

            # Handle table Product ( live - die)
            list_order2 = list_order.values('kdp_product_publish__related_users__username',
                                            'kdp_product_publish__related_users__role',
                                            'kdp_product_publish__status',
                                            'kdp_product_publish__asin').distinct()
            df2 = pandas.DataFrame(list_order2).get(['kdp_product_publish__related_users__username',
                                                     'kdp_product_publish__related_users__role',
                                                     'kdp_product_publish__status',
                                                     'kdp_product_publish__asin']).drop_duplicates()
            result_2 = pandas.pivot_table(df2,
                                          values='kdp_product_publish__asin',
                                          index=['kdp_product_publish__related_users__username',
                                                 'kdp_product_publish__related_users__role'],
                                          columns=['kdp_product_publish__status'],
                                          aggfunc=np.count_nonzero).reset_index()

            # Merge 2 table
            result = result_2.merge(result_1).replace({nan: 0}).to_dict('records')

            for item in result:
                if 'die' not in item:
                    item['die'] = 0
                if 'live' not in item:
                    item['live'] = 0
                user_team = KDPTeam.objects.filter(Q(leader__username=item['kdp_product_publish__related_users__username'])
                                                   | Q(
                    assigned_users__username=item['kdp_product_publish__related_users__username'])).first()
                if user_team:
                    item['team'] = user_team.name
                else:
                    item['team'] = ''
                for key, value in item.items():
                    if key == 'total_royalty_USD':
                        item[key] = round(value, 2)
            return result
        else:
            return [{
                'kdp_product_publish__related_users__username': '0',
                'kdp_product_publish__related_users__role': '0',
                'total_units': '0',
                'total_royalty_USD': '0',
                'team': '0',
                'live': '0',
                'die': '0'
            }]
    except:
        return [{
            'kdp_product_publish__related_users__username': '0',
            'kdp_product_publish__related_users__role': '0',
            'total_units': '0',
            'total_royalty_USD': '0',
            'team': '0',
            'live': '0',
            'die': '0'
        }]
