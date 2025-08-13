import json
import math
from datetime import date, timedelta

import pandas
import rollbar
from dateutil.relativedelta import relativedelta
from django.db.models import Sum
from django.db.models.functions import TruncMonth

from kdp.models import KDPCache, KDPPayment, KDPTeam, KDPSale
from .kdp_chart import convert_payment_to_chart
from newmoon.celery import app
from newmoon.utils import send_noti_telegram


@app.task(name="test_default_worker")
def test_default_worker():
    print("*************RUN DEFAULT WORKER *************")


@app.task(name="test_hard_worker", queue="hard")
def test_hard_worker():
    print("*************RUN HARD WORKER *************")


@app.task(name="cal_payment_chart_admin", queue="hard")
def cal_payment_chart_admin():
    today = date.today()
    last_day_of_prev_month = today.replace(day=1) - timedelta(days=1)
    start_day_of_this_months = today.replace(day=1)
    start_day_of_last_3_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(
        months=2)
    start_day_of_last_6_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(
        months=5)
    start_day_of_last_12_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(
        months=11)
    try:
        data_chart_3_months = convert_data_chart_payment_admin(start_day_of_last_3_months, last_day_of_prev_month)
        data_chart_6_months = convert_data_chart_payment_admin(start_day_of_last_6_months, last_day_of_prev_month)
        data_chart_12_months = convert_data_chart_payment_admin(start_day_of_last_12_months, last_day_of_prev_month)
        data_chart_this_months = convert_data_chart_payment_admin(start_day_of_this_months, today)
        data_json = {'3_months': {'max_vAxis': data_chart_3_months.pop(), 'data': data_chart_3_months},
                     '6_months': {'max_vAxis': data_chart_6_months.pop(), 'data': data_chart_6_months},
                     '12_months': {'max_vAxis': data_chart_12_months.pop(), 'data': data_chart_12_months},
                     'this_months': {'max_vAxis': data_chart_this_months.pop(), 'data': data_chart_this_months},
                     }
        data_cache = json.dumps(data_json)
    except:
        # rollbar.report_message('error convert data', 'warning')
        send_noti_telegram(msg="Calculating Chart Payment Admin - Failed 1")
    obj_cache_chart = KDPCache.objects.filter(name='chart_payment_admin').first()
    try:
        if obj_cache_chart:
            obj_cache_chart.cache = data_cache
            obj_cache_chart.updated = date.today().isoformat()
            obj_cache_chart.save()
        else:
            obj_cache = KDPCache.objects.create(name='chart_payment_admin', cache=data_cache,
                                                updated=date.today().isoformat())
    except:
        # rollbar.report_message('error save cache', 'warning')
        send_noti_telegram(msg="Calculating Chart Payment Admin - Failed 1")
    send_noti_telegram(msg="Calculating Chart Payment Admin - COMPLETED")
    return 'done'


def convert_data_chart_payment_admin(start_day, end_day):

    obj_payments = KDPPayment.objects.filter(
        payment_date__range=(start_day, end_day)).values('payment_date', 'status').annotate(
        total=Sum('payout_amount')).order_by('payment_date')
    # obj_payments = KDPPayment.objects.filter(payment_date__range=(start_day, end_day)) \
    #     .annotate(date=TruncMonth('payment_date')) \
    #     .values('date', 'status') \
    #     .annotate(total=Sum('payout_amount')) \
    #     .order_by('payment_date')
    data_chart = []
    list_team = KDPTeam.objects.all().order_by('name')
    _header_chart = ['Months']
    for team in list_team:
        _header_chart[len(_header_chart):len(_header_chart)] = [f'Paid {team.name}', f'Pending {team.name}',
                                                                f'Failed {team.name}']
    data_chart.append(_header_chart)
    try:
        list_month = []
        if obj_payments:
            max_vAxis = 0
            for item in obj_payments:
                _date = [item['payment_date'].strftime(f'%m-%Y')]
                if _date not in list_month:
                    list_month.append(_date)

            for team in list_team:
                obj_payments_team = obj_payments.filter(kdp_account__team=team)
                if obj_payments_team:
                    data_chart_team = convert_payment_to_chart(obj_payments_team, monthly=True)
                    for month in list_month:
                        len_month = len(month)
                        for item in data_chart_team:
                            if item[0] == month[0]:
                                month[len(month):len(month)] = [item[1], item[2], item[3]]
                                _max = int(item[1]) + int(item[2]) + int(item[3])
                                if max_vAxis < _max:
                                    max_vAxis = _max
                        if len(month) == len_month:
                            month[len(month):len(month)] = [0, 0, 0]
                else:
                    for month in list_month:
                        month[len(month):len(month)] = [0, 0, 0]

            for item in list_month:
                data_chart.append(item)
            data_chart.append(max_vAxis)
    except Exception as e:
        # rollbar.report_message('convert data chart ', 'warning')
        send_noti_telegram(msg=f"Calculating Chart Payment Admin - Failed 3 - {e}")
    return data_chart


@app.task(name="cal_payment_all", queue="hard")
def cal_payment_all():
    try:
        obj_payment_all = KDPPayment.objects.values('status').annotate(total=Sum('payout_amount'))
        data_json = {}
        for _obj in obj_payment_all:
            data_json[_obj['status']] = _obj['total']
        data_cache = json.dumps(data_json)
        obj_cache_chart = KDPCache.objects.filter(name='chart_payment_all').first()
        if obj_cache_chart:
            obj_cache_chart.cache = data_cache
            obj_cache_chart.updated = date.today().isoformat()
            obj_cache_chart.save()
        else:
            obj_cache = KDPCache.objects.create(name='chart_payment_all', cache=data_cache,
                                                updated=date.today().isoformat())
        send_noti_telegram(msg="Calculating Total Payment Admin - COMPLETED")
    except:
        send_noti_telegram(msg=f"Calculating Total Payment Admin - FAILED")
    return 'done'


@app.task(name="cal_sale_admin", queue="hard")
def cal_sale_admin():
    try:
        today = date.today()
        last_day_of_prev_month = today.replace(day=1) - timedelta(days=1)
        this_months = today.replace(day=1)
        last_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day)
        start_3_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(months=2)
        start_6_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(months=5)
        start_12_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(months=11)

        data_json = {
            '3_months': handle_data_chart_sale_admin(start_3_months, last_day_of_prev_month),
            '6_months': handle_data_chart_sale_admin(start_6_months, last_day_of_prev_month),
            '12_months': handle_data_chart_sale_admin(start_12_months, last_day_of_prev_month),
            'this_month': handle_data_chart_sale_admin(this_months, today),
            'last_month': handle_data_chart_sale_admin(last_months, last_day_of_prev_month),
            'all_time': handle_data_chart_sale_admin(last_months, last_day_of_prev_month, all_time=True),
        }
        data_cache = json.dumps(data_json)
        obj_cache_chart = KDPCache.objects.filter(name='chart_sale_admin').first()
        if obj_cache_chart:
            obj_cache_chart.cache = data_cache
            obj_cache_chart.updated = date.today().isoformat()
            obj_cache_chart.save()
        else:
            KDPCache.objects.create(name='chart_sale_admin', cache=data_cache, updated=date.today().isoformat())
    except Exception as e:
        send_noti_telegram(msg=f"Calculating Chart Sale Admin - Failed - {e} ")
    send_noti_telegram(msg="Calculating Chart Sale Admin - COMPLETED")


def handle_data_chart_sale_admin(start_day, end_day, all_time=False):
    data = [['date', 'KDP01', 'KDP02', 'KDP03']]

    if not all_time:
        obj_sale = KDPSale.objects.filter(ordered_at__range=(start_day, end_day)) \
            .values('ordered_at', 'kdp_account__team__name') \
            .annotate(total=Sum('units_sold')) \
            .order_by('ordered_at')
    else:
        obj_sale = KDPSale.objects.all() \
            .values('ordered_at', 'kdp_account__team__name') \
            .annotate(total=Sum('units_sold')) \
            .order_by('ordered_at')
    if not obj_sale:
        data.append(['0-0-0000', 0, 0, 0])
        return data
    df = pandas.DataFrame(obj_sale).get(['ordered_at', 'kdp_account__team__name', 'total'])
    df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')

    result = df.groupby([df['ordered_at'].dt.strftime('%Y-%m'), 'kdp_account__team__name']).sum() \
        .pivot_table('total', ['ordered_at'], 'kdp_account__team__name').reset_index().values.tolist()

    for item in result:
        _data = [0 if value != value else value for value in item]
        data.append(_data)
    return data
