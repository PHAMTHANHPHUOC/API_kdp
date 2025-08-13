import json
from datetime import date, timedelta

import pandas
from dateutil.relativedelta import relativedelta
from django.db.models import Sum, Count

from kdp.models import KDPCache, KDPProductPublish, KDPTeam, KDPSale, KDPCurrency, KDPPayment
from newmoon.celery import app
from newmoon.utils import send_noti_telegram


@app.task(name="cal_chart_payment", queue="hard")
def cal_chart_payment():
    try:
        # Daily Amin
        range_date_30 = (date.today() - timedelta(days=30)).isoformat()

        list_payment_daily = KDPPayment.objects.filter(payment_date__range=(range_date_30, date.today())) \
            .values('payment_date', 'status') \
            .annotate(total=Sum('payout_amount')) \
            .order_by('payment_date')

        data_chart_daily = convert_payment_to_chart(list_payment_daily, monthly=False)

        data_json = {'admin': {}}
        data_json.get('admin')['daily'] = data_chart_daily

        # Monthly Admin
        today = date.today()
        last_day_of_prev_month = today.replace(day=1) - timedelta(days=1)
        start_day_of_last_12_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(
            months=11)

        list_payment_monthly = KDPPayment.objects.filter(payment_date__range=(start_day_of_last_12_months, today)) \
            .values('payment_date', 'status') \
            .annotate(total=Sum('payout_amount')) \
            .order_by('payment_date')

        data_chart_monthly = convert_payment_to_chart(list_payment_monthly, monthly=True)
        data_json.get('admin')['monthly'] = data_chart_monthly

        data_json.get('admin')['updated'] = date.today().isoformat()

        # Handle Team
        list_team = KDPTeam.objects.all()
        for team in list_team:
            # Daily Team
            list_payment_daily_team = list_payment_daily.filter(kdp_account__team=team)
            data_chart_daily_team = convert_payment_to_chart(list_payment_daily_team, monthly=False)
            data_json[team.name] = {'daily': data_chart_daily_team}
            # Monthly Team
            list_payment_monthly_team = list_payment_monthly.filter(kdp_account__team=team)
            data_chart_monthly_team = convert_payment_to_chart(list_payment_monthly_team, monthly=True)
            data_json.get(team.name)['monthly'] = data_chart_monthly_team
            data_json.get(team.name)['updated'] = date.today().isoformat()

        data_cache = json.dumps(data_json)
        obj_cache_chart = KDPCache.objects.filter(name='chart_payment').first()
        if obj_cache_chart:
            obj_cache_chart.cache = data_cache
            obj_cache_chart.updated = date.today().isoformat()
            obj_cache_chart.save()
        else:
            obj_cache = KDPCache.objects.create(name='chart_payment', cache=data_cache,
                                                updated=date.today().isoformat())
        send_noti_telegram(msg="Calculating Chart Payment - COMPLETED")
    except Exception as e:
        send_noti_telegram(msg=f"Calculating Chart Payment - FAILED - {e}")


def convert_payment_to_chart(list_payment, monthly=True):
    if list_payment:
        list_payment = list(list_payment)
        data_chart = [["date", "paid", "pending", "failed"]]

        if monthly:
            for item in list_payment:
                item['date'] = item['payment_date'].strftime('%m-%Y')
        else:
            for item in list_payment:
                item['date'] = item['payment_date'].strftime('%m-%d-%Y')

        df = pandas.DataFrame(list_payment).get(['date', 'status', 'total'])
        total = df.groupby(["date", "status"], sort=False).sum().reset_index()
        products_list = total.values.tolist()
        _data = {}
        for item in products_list:
            try:
                check = _data.get(item[0])
                _data.get(item[0])[item[1]] = item[2]
            except:
                _data[item[0]] = {item[1]: item[2]}

        for key, value in _data.items():
            _payment = {'date': key, 'Paid': 0, 'Pending': 0, 'Failed': 0}
            for _key, _value in value.items():
                _payment[_key] = _value
            data_chart.append([_payment['date'], _payment['Paid'], _payment['Pending'], _payment['Failed']])
        return data_chart
    else:
        data_chart = [["date", "paid", "pending", "failed"], ["error", 0, 0, 0]]
        return data_chart


@app.task(name="cal_chart_royalty_and_listing", queue="hard")
def cal_chart_royalty_and_listing():
    try:
        # Array Currency in Sale
        currencies = KDPSale.objects.values('currency').annotate(total=Count('currency'))
        list_currency = {}
        for currency in currencies:
            obj_currency = KDPCurrency.objects.filter(currency__icontains=currency['currency']).first()
            list_currency[currency['currency']] = obj_currency.rate

        range_day_30 = (date.today() - timedelta(days=30)).isoformat()

        # Admin Daily
        list_royalty_daily = KDPSale.objects.filter(ordered_at__gt=range_day_30).values('ordered_at', 'currency',
                                                                                         'royalty',
                                                                                         'listing_price').order_by(
            'ordered_at')
        chart_data_royalty_daily = convert_royalty_to_chart(list_royalty_daily, list_currency)

        # Admin Monthly
        range_month_12 = (date.today() - timedelta(days=365)).isoformat()
        list_royalty_monthy = KDPSale.objects.filter(ordered_at__gt=range_month_12).values('ordered_at', 'currency',
                                                                                            'royalty',
                                                                                            'listing_price').order_by(
            'ordered_at')
        chart_data_royalty_monthly = convert_royalty_to_chart(list_royalty_monthy, list_currency, 'monthly')
        data_json = {'admin': {}}
        data_json.get('admin')['daily'] = chart_data_royalty_daily
        data_json.get('admin')['monthly'] = chart_data_royalty_monthly
        # Handle Team
        list_team = KDPTeam.objects.all()
        for team in list_team:
            # Daily Team
            list_royalty_daily_team = list_royalty_daily.filter(kdp_account__team=team)
            data_chart_daily_team = convert_royalty_to_chart(list_royalty_daily_team, list_currency)
            data_json[team.name] = {'daily': data_chart_daily_team}

            # Monthly Team
            list_royalty_monthy_team = list_royalty_monthy.filter(kdp_account__team=team)
            data_chart_monthly_team = convert_royalty_to_chart(list_royalty_monthy_team, list_currency, 'monthly')
            data_json.get(team.name)['monthly'] = data_chart_monthly_team

        data_cache = json.dumps(data_json)

        obj_cache_chart = KDPCache.objects.filter(name='chart_royalty').first()
        if obj_cache_chart:
            obj_cache_chart.cache = data_cache
            obj_cache_chart.updated = date.today().isoformat()
            obj_cache_chart.save()
        else:
            obj_cache = KDPCache.objects.create(name='chart_royalty', cache=data_cache,
                                                updated=date.today().isoformat())
        send_noti_telegram(msg="Calculating Chart Royalty  - COMPLETED")
    except Exception as e:
        send_noti_telegram(msg=f"Calculating Chart Royalty  - FAILED - {e}")


def convert_royalty_to_chart(list_royalty, list_currency, monthly=None):
    data_order_royalty = [
        ['Ordered at', 'Listing', 'Royalty'],
    ]
    if not list_royalty:
        return data_order_royalty
    for item in list_royalty:
        item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
        if monthly:
            item['ordered_at'] = item['ordered_at'].strftime('%m-%Y')
        else:
            item['ordered_at'] = item['ordered_at'].strftime('%m-%d-%Y')
    df = pandas.DataFrame(list_royalty).get(['ordered_at', 'total_royalty_USD', 'listing_price'])
    total = df.groupby("ordered_at", sort=False).sum().reset_index()
    products_list = total.values.tolist()
    for item in products_list:
        _data = [item[0], item[2], item[1]]
        data_order_royalty.append(_data)
    return data_order_royalty


@app.task(name="cal_chart_sale_and_refund", queue="hard")
def cal_chart_sale_and_refund():
    try:
        range_date_daily = (date.today() - timedelta(days=30)).isoformat()
        range_date_monthly = (date.today() - timedelta(days=365)).isoformat()
        # Admin  Daily
        list_data_sale_daily = KDPSale.objects.filter(ordered_at__gt=range_date_daily).values('ordered_at').annotate(
            total_sold=Sum('units_sold'), total_refund=Sum('units_refunded')).order_by('ordered_at')
        data_chart_sale_daily = convert_sale_to_chart(list_data_sale_daily)

        # Admin Monthly
        list_data_sale_monthly = KDPSale.objects.filter(ordered_at__gt=range_date_monthly).values(
            'ordered_at').annotate(
            total_sold=Sum('units_sold'), total_refund=Sum('units_refunded')).order_by('ordered_at')
        data_chart_sale_monthly = convert_sale_to_chart(list_data_sale_monthly, 'monthly')

        data_json = {'admin': {}}
        data_json.get('admin')['daily'] = data_chart_sale_daily
        data_json.get('admin')['monthly'] = data_chart_sale_monthly

        # Handle Team
        list_team = KDPTeam.objects.all()
        for team in list_team:
            # Daily
            list_data_sale_daily_team = list_data_sale_daily.filter(kdp_account__team=team)
            data_chart_sale_daily_team = convert_sale_to_chart(list_data_sale_daily_team)
            data_json[team.name] = {'daily': data_chart_sale_daily_team}
            # Monthly
            list_data_sale_monthly_team = list_data_sale_monthly.filter(kdp_account__team=team)
            data_chart_sale_monthly_team = convert_sale_to_chart(list_data_sale_monthly_team, 'monthly')
            data_json.get(team.name)['monthly'] = data_chart_sale_monthly_team

        data_cache = json.dumps(data_json)

        obj_cache_chart = KDPCache.objects.filter(name='chart_sale').first()
        if obj_cache_chart:
            obj_cache_chart.cache = data_cache
            obj_cache_chart.updated = date.today().isoformat()
            obj_cache_chart.save()
        else:
            obj_cache = KDPCache.objects.create(name='chart_sale', cache=data_cache,
                                                updated=date.today().isoformat())
        send_noti_telegram(msg="Calculating Chart Sale  - COMPLETED")
    except Exception as e:
        send_noti_telegram(msg=f"Calculating Chart Sale  - FAILED - {e}")


def convert_sale_to_chart(list_sale, monthly=None):
    data_sales = [
        ['Ordered at', 'Sales', 'Refund'],
    ]
    if not list_sale:
        return data_sales
    for item in list_sale:
        if monthly:
            item['ordered_at'] = item['ordered_at'].strftime('%m-%Y')
        else:
            item['ordered_at'] = item['ordered_at'].strftime('%m-%d-%Y')
    df = pandas.DataFrame(list_sale).get(['ordered_at', 'total_sold', 'total_refund'])
    total = df.groupby("ordered_at", sort=False).sum().reset_index()
    products_list = total.values.tolist()
    for item in products_list:
        _data = [item[0], item[1], item[2]]
        data_sales.append(_data)
    return data_sales


@app.task(name="cal_chart_market", queue="hard")
def cal_chart_market():
    try:
        # Array Currency in Order
        currencies = KDPSale.objects.values('currency').annotate(total=Count('currency'))
        list_currency = {}
        for currency in currencies:
            obj_currency = KDPCurrency.objects.filter(currency__icontains=currency['currency']).first()
            list_currency[currency['currency']] = obj_currency.rate

        range_day_weekly = (date.today() - timedelta(days=7)).isoformat()
        range_day_daily = (date.today() - timedelta(days=30)).isoformat()
        range_day_monthly = (date.today() - timedelta(days=365)).isoformat()
        # Admin Weekly
        list_data_market_weekly = KDPSale.objects.filter(
            ordered_at__gt=range_day_weekly).values('marketplace',
                                                    'currency').annotate(total_units_sold=Sum('units_sold'),
                                                                         total_royalty=Sum('royalty'))
        data_chart_weekly = convert_market_to_chart(list_data_market_weekly, list_currency)
        # Admin Daily
        list_data_market_daily = KDPSale.objects.filter(
            ordered_at__gt=range_day_daily).values('marketplace',
                                                   'currency').annotate(total_units_sold=Sum('units_sold'),
                                                                        total_royalty=Sum('royalty'))
        data_chart_daily = convert_market_to_chart(list_data_market_daily, list_currency)
        # Admin Monthly
        list_data_market_monthly = KDPSale.objects.filter(
            ordered_at__gt=range_day_monthly).values('marketplace',
                                                     'currency').annotate(total_units_sold=Sum('units_sold'),
                                                                          total_royalty=Sum('royalty'))
        data_chart_monthly = convert_market_to_chart(list_data_market_monthly, list_currency)

        data_json = {'admin': {}}
        data_json.get('admin')['weekly'] = data_chart_weekly
        data_json.get('admin')['daily'] = data_chart_daily
        data_json.get('admin')['monthly'] = data_chart_monthly

        # Handle Team
        list_team = KDPTeam.objects.all()
        for team in list_team:
            list_data_market_weekly_team = list_data_market_weekly.filter(kdp_account__team=team)
            data_chart_weekly_team = convert_market_to_chart(list_data_market_weekly_team, list_currency)
            data_json[team.name] = {'weekly': data_chart_weekly_team}

            list_data_market_daily_team = list_data_market_daily.filter(kdp_account__team=team)
            data_chart_daily_team = convert_market_to_chart(list_data_market_daily_team, list_currency)
            data_json.get(team.name)['daily'] = data_chart_daily_team

            list_data_market_monthly_team = list_data_market_monthly.filter(kdp_account__team=team)
            data_chart_monthly_team = convert_market_to_chart(list_data_market_monthly_team, list_currency)
            data_json.get(team.name)['monthly'] = data_chart_monthly_team

        data_cache = json.dumps(data_json)
        obj_cache_chart = KDPCache.objects.filter(name='chart_market').first()
        if obj_cache_chart:
            obj_cache_chart.cache = data_cache
            obj_cache_chart.updated = date.today().isoformat()
            obj_cache_chart.save()
        else:
            obj_cache = KDPCache.objects.create(name='chart_market', cache=data_cache,
                                                updated=date.today().isoformat())
        send_noti_telegram(msg="Calculating Chart Market -- COMPLETED")
    except Exception as e:
        send_noti_telegram(msg=f"Calculating Chart Market -- FAILED - {e}")


def convert_market_to_chart(list_market, list_currency):
    data_market = [
        ["Market", "Units Sold", "Royalty"]
    ]
    if not list_market:
        return data_market
    for item in list_market:
        item['total_royalty_USD'] = round(item['total_royalty'] / list_currency.get(item['currency']), 2)
    df = pandas.DataFrame(list_market)
    total = df.get(['marketplace', 'total_units_sold', 'total_royalty_USD']).groupby("marketplace").sum().reset_index()
    products_list = total.values.tolist()
    for item in products_list:
        _data = [item[0], item[1], item[2]]
        data_market.append(_data)

    return data_market


@app.task(name="cal_chart_calender_sold", queue="hard")
def cal_chart_calender_sold():
    data_json = {'admin': {
        "top_10": handle_convert_to_top('admin', 10),
        "top_50": handle_convert_to_top('admin', 50),
        "top_100": handle_convert_to_top('admin', 100),
    }}

    list_team = KDPTeam.objects.all()
    for team in list_team:
        data_json[team.name] = {
            "top_10": handle_convert_to_top(team, 10),
            "top_50": handle_convert_to_top(team, 50),
            "top_100": handle_convert_to_top(team, 100),
        }
    data_cache = json.dumps(data_json)

    obj_cache_chart = KDPCache.objects.filter(name='chart_calender_sold').first()
    if obj_cache_chart:
        obj_cache_chart.cache = data_cache
        obj_cache_chart.updated = date.today().isoformat()
        obj_cache_chart.save()
    else:
        obj_cache = KDPCache.objects.create(name='chart_calender_sold', cache=data_cache,
                                            updated=date.today().isoformat())
    send_noti_telegram(msg="Calculating Chart Calender Sold - COMPLETED")
    return 'done'


def handle_convert_to_top(team, top):
    # Array Currency in Order
    currencies = KDPSale.objects.values('currency').annotate(total=Count('currency'))
    list_currency = {}
    for currency in currencies:
        obj_currency = KDPCurrency.objects.filter(currency__icontains=currency['currency']).first()
        list_currency[currency['currency']] = obj_currency.rate

    today = date.today()
    range_day_daily = (date.today() - timedelta(days=30)).isoformat()
    last_day_of_prev_month = today.replace(day=1) - timedelta(days=1)
    start_day_of_this_months = today.replace(day=1)
    start_day_of_last_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day)
    start_day_of_last_3_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(
        months=2)
    start_day_of_last_6_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(
        months=5)
    start_day_of_last_12_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(
        months=11)
    return {
        '30_days': convert_data_chart_calender_sold(team, range_day_daily, today, list_currency, top=top),
        '3_months': convert_data_chart_calender_sold(team, start_day_of_last_3_months, last_day_of_prev_month,
                                                     list_currency, top=top),
        '6_months': convert_data_chart_calender_sold(team, start_day_of_last_6_months, last_day_of_prev_month,
                                                     list_currency, top=top),
        '12_months': convert_data_chart_calender_sold(team, start_day_of_last_12_months, last_day_of_prev_month,
                                                      list_currency,
                                                      top=top),
        'this_month': convert_data_chart_calender_sold(team, start_day_of_this_months, today, list_currency, top=top),
        'last_month': convert_data_chart_calender_sold(team, start_day_of_last_months, last_day_of_prev_month,
                                                       list_currency, top=top),
    }


def convert_data_chart_calender_sold(team, start_day, end_day, list_currency, top=10):
    if team == 'admin':
        list_obj_order = KDPSale.objects.filter(ordered_at__range=(start_day, end_day)) \
            .values('kdp_product_publish__image_url',
                    'kdp_product_publish__title',
                    'kdp_product_publish__asin',
                    'units_sold',
                    'currency',
                    'royalty',
                    )

    else:
        list_obj_order = KDPSale.objects.filter(ordered_at__range=(start_day, end_day), kdp_account__team=team) \
            .values('kdp_product_publish__image_url',
                    'kdp_product_publish__title',
                    'kdp_product_publish__asin',
                    'units_sold',
                    'currency',
                    'royalty',
                    )
    data = [["image", "title", "asin", "Sold", "Royalty($)"]]
    if list_obj_order:
        for item in list_obj_order:
            item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
        df = pandas.DataFrame(list_obj_order)
        total = df.groupby(['kdp_product_publish__image_url',
                            'kdp_product_publish__title',
                            'kdp_product_publish__asin']).sum().nlargest(n=int(top), columns=['units_sold']).reset_index()
        products_list = total.values.tolist()  # .to_dict('records')

        for item in products_list:
            image_url = f"<img src='{str(item[0]).replace('http', 'https')}' />"
            royalty = round(item[5], 2)
            _data = [image_url, item[1], item[2], item[3], royalty]
            data.append(_data)
        return data
    else:
        data.append(['0', '0', '0', '0', '0'])
        return data


@app.task(name="cal_chart_product_tag", queue="hard")
def cal_chart_product_tag():
    try:
        # get list currency in Order
        currencies = KDPSale.objects.values('currency').annotate(total=Count('currency'))
        list_currency = {}
        for currency in currencies:
            obj_currency = KDPCurrency.objects.filter(currency__icontains=currency['currency']).first()
            list_currency[currency['currency']] = obj_currency.rate

        today = date.today()
        range_day_daily = (date.today() - timedelta(days=7)).isoformat()
        last_day_of_prev_month = today.replace(day=1) - timedelta(days=1)
        this_months = today.replace(day=1)
        last_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day)
        start_3_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(months=2)
        start_6_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(months=5)
        start_12_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(months=11)

        data_json = {'admin': {
            '7_days': handle_data_chart_product_tag('admin', range_day_daily, today, list_currency),
            '3_months': handle_data_chart_product_tag('admin', start_3_months, last_day_of_prev_month, list_currency),
            '6_months': handle_data_chart_product_tag('admin', start_6_months, last_day_of_prev_month, list_currency),
            '12_months': handle_data_chart_product_tag('admin', start_12_months, last_day_of_prev_month, list_currency),
            'this_month': handle_data_chart_product_tag('admin', this_months, today, list_currency),
            'last_month': handle_data_chart_product_tag('admin', last_months, last_day_of_prev_month, list_currency),
            'all_time': handle_data_chart_product_tag('admin', last_months, last_day_of_prev_month, list_currency,
                                                      all_time=True),
        }}

        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                '7_days': handle_data_chart_product_tag(team, range_day_daily, today, list_currency),
                '3_months': handle_data_chart_product_tag(team, start_3_months, last_day_of_prev_month, list_currency),
                '6_months': handle_data_chart_product_tag(team, start_6_months, last_day_of_prev_month, list_currency),
                '12_months': handle_data_chart_product_tag(team, start_12_months, last_day_of_prev_month,
                                                           list_currency),
                'this_month': handle_data_chart_product_tag(team, this_months, today, list_currency),
                'last_month': handle_data_chart_product_tag(team, last_months, last_day_of_prev_month, list_currency),
                'all_time': handle_data_chart_product_tag(team, last_months, last_day_of_prev_month, list_currency,
                                                          all_time=True),
            }
        data_cache = json.dumps(data_json)
        obj_cache_chart = KDPCache.objects.filter(name='chart_product_tag').first()
        if obj_cache_chart:
            obj_cache_chart.cache = data_cache
            obj_cache_chart.updated = date.today().isoformat()
            obj_cache_chart.save()
        else:
            KDPCache.objects.create(name='chart_product_tag', cache=data_cache, updated=date.today().isoformat())
        send_noti_telegram(msg="Calculating Chart Product Tag - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Product Tag - FAILED - {ex}")


def handle_data_chart_product_tag(team, start_day, end_day, list_currency, all_time=False):
    data_chart = [['niche', 'total_units', 'total_royalty']]
    if team == 'admin':
        if all_time:
            products_filter = KDPProductPublish.objects.all().filter(type__isnull=False)\
                .values('type')\
                .annotate(total_units=Sum('total_units_sold'), total_royalty=Sum('total_royalty'))
            df = pandas.DataFrame(products_filter)
            total = df.get(['type', 'total_units', 'total_royalty']) \
                .groupby("type") \
                .sum() \
                .reset_index()
            result = total.values.tolist()
            for item in result:
                _data = [item[0], item[1], round(item[2], 2)]
                data_chart.append(_data)
            return data_chart
        else:
            orders = KDPSale.objects.filter(ordered_at__range=(start_day, end_day))\
                .values('kdp_product_publish__book_type', 'units_sold', 'royalty', 'currency')\
                .annotate(total_unit=Sum('units_sold'), total_royalty=Sum('royalty'))

            if orders:
                for order in orders:
                    order['total_royalty_USD'] = round(order['total_royalty'] / list_currency.get(order['currency']), 2)
                df = pandas.DataFrame(orders)
                total = df.get(['kdp_product_publish__book_type', 'total_unit', 'total_royalty_USD']) \
                    .groupby("kdp_product_publish__book_type") \
                    .sum() \
                    .reset_index()

                products_list = total.values.tolist()
                for item in products_list:
                    _data = [item[0], item[1], round(item[2], 2)]
                    data_chart.append(_data)
                return data_chart
            else:
                data_chart.append(['0', 0, 0])
                return data_chart
    else:
        if all_time:
            products_filter = KDPProductPublish.objects.filter(kdp_account__team=team, type__isnull=False) \
                .values('type') \
                .annotate(total_units=Sum('total_units_sold'), total_royalty=Sum('total_royalty'))

            if products_filter:
                df = pandas.DataFrame(products_filter)
                total = df.get(['type', 'total_units', 'total_royalty']) \
                    .groupby("type") \
                    .sum() \
                    .reset_index()
                result = total.values.tolist()
                for item in result:
                    _data = [item[0], item[1], round(item[2], 2)]
                    data_chart.append(_data)
                return data_chart
            else:
                data_chart.append(['0', 0, 0])
                return data_chart
        else:
            orders = KDPSale.objects.filter(ordered_at__range=(start_day, end_day), kdp_account__team=team) \
                .values('kdp_product_publish__book_type', 'units_sold', 'royalty', 'currency') \
                .annotate(total_unit=Sum('units_sold'), total_royalty=Sum('royalty'))

            if orders:
                for order in orders:
                    order['total_royalty_USD'] = round(order['total_royalty'] / list_currency.get(order['currency']), 2)
                df = pandas.DataFrame(orders)
                total = df.get(['kdp_product_publish__book_type', 'total_unit', 'total_royalty_USD']) \
                    .groupby("kdp_product_publish__book_type") \
                    .sum() \
                    .reset_index()

                products_list = total.values.tolist()
                for item in products_list:
                    _data = [item[0], item[1], round(item[2], 2)]
                    data_chart.append(_data)
                return data_chart
            else:
                data_chart.append(['0', 0, 0])
                return data_chart


@app.task(name="cal_chart_royalty_and_sale", queue="hard")
def cal_chart_royalty_and_sale():
    try:
        list_currency = get_currency_model(KDPSale)

        today = date.today()
        range_day_daily = (date.today() - timedelta(days=7)).isoformat()
        last_day_of_prev_month = today.replace(day=1) - timedelta(days=1)
        this_months = today.replace(day=1)
        last_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day)
        start_3_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(months=2)
        start_6_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(months=5)
        start_12_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day) - relativedelta(months=11)

        data_json = {'admin': {
            '7_days': handle_chart_royalty_and_sale('admin', range_day_daily, today, list_currency, everyday=True),
            'this_month': handle_chart_royalty_and_sale('admin', this_months, today, list_currency, everyday=True),
            'last_month': handle_chart_royalty_and_sale('admin', last_months, last_day_of_prev_month, list_currency,
                                                        everyday=True),
            '3_months': handle_chart_royalty_and_sale('admin', start_3_months, last_day_of_prev_month, list_currency),
            '6_months': handle_chart_royalty_and_sale('admin', start_6_months, last_day_of_prev_month, list_currency),
            '12_months': handle_chart_royalty_and_sale('admin', start_12_months, last_day_of_prev_month, list_currency),
            'all_time': handle_chart_royalty_and_sale('admin', last_months, last_day_of_prev_month, list_currency,
                                                      all_time=True),
        }}

        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                '7_days': handle_chart_royalty_and_sale(team, range_day_daily, today, list_currency, everyday=True),
                'this_month': handle_chart_royalty_and_sale(team, this_months, today, list_currency, everyday=True),
                'last_month': handle_chart_royalty_and_sale(team, last_months, last_day_of_prev_month, list_currency,
                                                            everyday=True),
                '3_months': handle_chart_royalty_and_sale(team, start_3_months, last_day_of_prev_month, list_currency),
                '6_months': handle_chart_royalty_and_sale(team, start_6_months, last_day_of_prev_month, list_currency),
                '12_months': handle_chart_royalty_and_sale(team, start_12_months, last_day_of_prev_month, list_currency),
                'all_time': handle_chart_royalty_and_sale(team, last_months, last_day_of_prev_month, list_currency,
                                                          all_time=True),
            }
        # print(type(data_json))
        data_cache = json.dumps(data_json)

        obj_cache_chart = KDPCache.objects.filter(name='chart_sale_and_royalty').first()
        if obj_cache_chart:
            obj_cache_chart.cache = data_cache
            obj_cache_chart.updated = date.today().isoformat()
            obj_cache_chart.save()
        else:
            KDPCache.objects.create(name='chart_sale_and_royalty', cache=data_cache, updated=date.today().isoformat())
        send_noti_telegram(msg="Calculating Chart Sale and Royalty - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Sale and Royalty - FAILED - {ex}")


def handle_chart_royalty_and_sale(team, start_date, end_date, list_currency, everyday=False, all_time=False):
    data_chart = [['date', 'royalty', 'sale']]
    obj_orders = KDPSale.objects.all().order_by('ordered_at')
    if team == 'admin':
        if all_time:
            list_order = obj_orders.values('ordered_at', 'units_sold', 'currency', 'royalty')
            if list_order:
                for item in list_order:
                    item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)

                df = pandas.DataFrame(list_order).get(['ordered_at', 'units_sold', 'total_royalty_USD'])
                df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')

                result = df.groupby([df['ordered_at'].dt.strftime('%m-%Y')], sort=False).sum().reset_index().values.tolist()
                for item in result:
                    _data = [item[0], round(float(item[2]), 2), item[1]]
                    data_chart.append(_data)
                return data_chart
            else:
                data_chart.append(['0', 0, 0])
                return data_chart
        elif everyday:
            list_order = obj_orders.filter(ordered_at__range=(start_date, end_date)).values('ordered_at', 'units_sold',
                                                                                            'currency', 'royalty')
            if list_order:
                for item in list_order:
                    item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
                # Handle
                df = pandas.DataFrame(list_order).get(['ordered_at', 'units_sold', 'total_royalty_USD'])
                df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')
                result = df.groupby([df['ordered_at'].dt.strftime('%m-%d-%Y')], sort=False).sum().reset_index().values.tolist()
                for item in result:
                    _data = [item[0], round(float(item[2]), 2), item[1]]
                    data_chart.append(_data)
                return data_chart
            else:
                data_chart.append(['0-000', 0, 0])
                return data_chart
        else:
            list_order = obj_orders.filter(ordered_at__range=(start_date, end_date)).values('ordered_at', 'units_sold',
                                                                                            'currency', 'royalty')
            if list_order:
                for item in list_order:
                    item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
                # Handle
                df = pandas.DataFrame(list_order).get(['ordered_at', 'units_sold', 'total_royalty_USD'])
                df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')
                result = df.groupby([df['ordered_at'].dt.strftime('%m-%Y')], sort=False).sum().reset_index().values.tolist()

                for item in result:
                    _data = [item[0], round(float(item[2]), 2), item[1]]
                    data_chart.append(_data)
                return data_chart
            else:
                data_chart.append(['0-000', 0, 0])
                return data_chart
    else:
        if all_time:
            list_order = obj_orders.filter(kdp_account__team=team).values('ordered_at', 'units_sold', 'currency',
                                                                          'royalty')
            if list_order:
                for item in list_order:
                    item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)

                df = pandas.DataFrame(list_order).get(['ordered_at', 'units_sold', 'total_royalty_USD'])
                df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')

                result = df.groupby([df['ordered_at'].dt.strftime('%m-%Y')], sort=False).sum().reset_index().values.tolist()
                for item in result:
                    _data = [item[0], round(float(item[2]), 2), item[1]]
                    data_chart.append(_data)
                return data_chart
            else:
                data_chart.append(['0-000', 0, 0])
                return data_chart
        elif everyday:
            list_order = obj_orders.filter(ordered_at__range=(start_date, end_date),
                                           kdp_account__team=team).values('ordered_at', 'units_sold',
                                                                          'currency', 'royalty')
            if list_order:
                for item in list_order:
                    item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
                # Handle
                df = pandas.DataFrame(list_order).get(['ordered_at', 'units_sold', 'total_royalty_USD'])
                df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')
                result = df.groupby([df['ordered_at'].dt.strftime('%m-%d-%Y')],
                                    sort=False).sum().reset_index().values.tolist()
                for item in result:
                    _data = [item[0], round(float(item[2]), 2), item[1]]
                    data_chart.append(_data)
                return data_chart
            else:
                data_chart.append(['0-000', 0, 0])
                return data_chart
        else:
            list_order = obj_orders.filter(ordered_at__range=(start_date, end_date),
                                           kdp_account__team=team).values('ordered_at', 'units_sold',
                                                                          'currency', 'royalty')
            if list_order:
                for item in list_order:
                    item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)
                # Handle
                df = pandas.DataFrame(list_order).get(['ordered_at', 'units_sold', 'total_royalty_USD'])
                df['ordered_at'] = pandas.to_datetime(df['ordered_at'], errors='coerce')
                result = df.groupby([df['ordered_at'].dt.strftime('%m-%Y')], sort=False).sum().reset_index().values.tolist()

                for item in result:
                    _data = [item[0], round(float(item[2]), 2), item[1]]
                    data_chart.append(_data)
                return data_chart
            else:
                data_chart.append(['0-000', 0, 0])
                return data_chart


def get_currency_model(model):
    list_currency = {}
    try:
        currencies = model.objects.values('currency').annotate(total=Count('currency'))
        if currencies:
            for currency in currencies:
                obj_currency = KDPCurrency.objects.filter(currency__icontains=currency['currency']).first()
                list_currency[currency['currency']] = obj_currency.rate
            return list_currency
        return list_currency
    except Exception as e:
        return list_currency
