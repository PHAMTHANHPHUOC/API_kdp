import json
from datetime import date

import pandas
from django.db.models import Sum

from newmoon.celery import app
from newmoon.utils import send_noti_telegram
from kdp.models import KDPCache, KDPSale
from .payment import drop_down_date


@app.task(name="chart_sale_all_team", queue="hard")
def chart_sale_all_team():
    try:
        _date = drop_down_date()
        data_json = {
            'this_month': handle_chart_sale_all_team(_date.get('this_month'), _date.get('today'), everyday=True),
            'last_30_days': handle_chart_sale_all_team(_date.get('30_days'), _date.get('today'), everyday=True),
            'last_month': handle_chart_sale_all_team(_date.get('last_month'), _date.get('last_day_of_prev_month'), everyday=True),
            '3_months': handle_chart_sale_all_team(_date.get('start_3_months'), _date.get('last_day_of_prev_month')),
            '6_months': handle_chart_sale_all_team(_date.get('start_6_months'), _date.get('last_day_of_prev_month')),
            '12_months': handle_chart_sale_all_team(_date.get('start_12_months'), _date.get('last_day_of_prev_month')),
            # 'all_time': handle_chart_sale_all_team(all_time=True),
        }
        data_cache = json.dumps(data_json)
        try:
            obj, created = KDPCache.objects.update_or_create(name='chart_sale_all_team_v2',
                defaults={'name': 'chart_sale_all_team_v2', 'cache': data_cache, 'updated': date.today()}, )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Sale All Team V2 - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating Chart Sale All Team V2 - COMPLETED")

    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Sale All Team V2 - FAILED - {ex}")


def handle_chart_sale_all_team(
    start_day="", end_day="", everyday=False, all_time=False
):
    data_labels = []
    data_KDP01 = []
    data_KDP02 = []
    data_KDP03 = []
    total_KDP01 = 0
    total_KDP02 = 0
    total_KDP03 = 0

    if not all_time:
        obj_sale = (
            KDPSale.objects.select_related("kdp_account__team")
            .filter(ordered_at__range=(start_day, end_day))
            .values("ordered_at", "kdp_account__team__name")
            .annotate(total=Sum("units_sold"))
            .order_by("ordered_at")
        )
    else:
        obj_sale = (
            KDPSale.objects.select_related("kdp_account__team")
            .values("ordered_at", "kdp_account__team__name")
            .annotate(total=Sum("units_sold"))
            .order_by("ordered_at")
        )

    if not obj_sale:
        return {
            "data": (
                {"name": "KDP01", "data": [0]},
                {"name": "KDP02", "data": [0]},
                {"name": "KDP03", "data": [0]},
            ),
            "labels": [0],
            "total_KDP01": total_KDP01,
            "total_KDP02": total_KDP02,
            "total_KDP03": total_KDP03,
        }

    format_date = "%m-%d-%Y" if everyday else "%m-%Y"

    df = pandas.DataFrame(obj_sale)
    df["ordered_at"] = pandas.to_datetime(df["ordered_at"], errors="coerce")
    df["date_formatted"] = df["ordered_at"].dt.strftime(format_date)

    try:
        result = (
            df.groupby(["date_formatted", "kdp_account__team__name"])["total"]
            .sum()
            .unstack(fill_value=0)
            .reset_index()
        )
        result = result.rename(columns={"date_formatted": "ordered_at"}).to_dict(
            "records"
        )

        for item in result:
            data_labels.append(item["ordered_at"])
            kdp01 = item.get("KDP01", 0)
            kdp02 = item.get("KDP02", 0)
            kdp03 = item.get("KDP03", 0)

            data_KDP01.append(kdp01)
            data_KDP02.append(kdp02)
            data_KDP03.append(kdp03)

            total_KDP01 += kdp01
            total_KDP02 += kdp02
            total_KDP03 += kdp03

        return {
            "data": (
                {"name": "KDP01", "data": data_KDP01},
                {"name": "KDP02", "data": data_KDP02},
                {"name": "KDP03", "data": data_KDP03},
            ),
            "labels": data_labels,
            "total_KDP01": total_KDP01,
            "total_KDP02": total_KDP02,
            "total_KDP03": total_KDP03,
        }
    except Exception as e:
        send_noti_telegram(msg=f"Error in handle_chart_sale_all_team: {str(e)}")
        return {
            "data": (
                {"name": "KDP01", "data": [0]},
                {"name": "KDP02", "data": [0]},
                {"name": "KDP03", "data": [0]},
            ),
            "labels": [0],
            "total_KDP01": 0,
            "total_KDP02": 0,
            "total_KDP03": 0,
        }
