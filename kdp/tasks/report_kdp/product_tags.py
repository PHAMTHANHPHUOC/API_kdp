import json
from datetime import date

import pandas
from django.db.models import Sum

from kdp.models import KDPCache, KDPTeam, KDPSale
from kdp.tasks.kdp_chart import get_currency_model
from kdp.tasks.report_kdp.payment import drop_down_date
from newmoon.celery import app
from newmoon.utils import send_noti_telegram


@app.task(name="chart_product_tags", queue="hard")
def chart_product_tags():
    try:
        _date = drop_down_date()
        data_json = {
            'all_team': {
                '2_weeks': handle_chart_product_tags('all_team', _date.get('2_weeks'), _date.get('today')),
                'last_30_days': handle_chart_product_tags('all_team', _date.get('30_days'), _date.get('today')),
                'this_month': handle_chart_product_tags('all_team', _date.get('this_month'), _date.get('today')),
                'last_month': handle_chart_product_tags('all_team', _date.get('last_month'),
                                                        _date.get('last_day_of_prev_month')),
                '3_months': handle_chart_product_tags('all_team', _date.get('start_3_months'),
                                                      _date.get('last_day_of_prev_month')),
                '6_months': handle_chart_product_tags('all_team', _date.get('start_6_months'),
                                                      _date.get('last_day_of_prev_month')),
                '12_months': handle_chart_product_tags('all_team', _date.get('start_12_months'),
                                                       _date.get('last_day_of_prev_month')),
                # 'all_time': handle_chart_product_type('all_team', all_time=True),
            }}

        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                '2_weeks': handle_chart_product_tags(team, _date.get('2_weeks'), _date.get('today')),
                'last_30_days': handle_chart_product_tags(team, _date.get('30_days'), _date.get('today')),
                'this_month': handle_chart_product_tags(team, _date.get('this_month'), _date.get('today')),
                'last_month': handle_chart_product_tags(team, _date.get('last_month'),
                                                        _date.get('last_day_of_prev_month')),
                '3_months': handle_chart_product_tags(team, _date.get('start_3_months'),
                                                      _date.get('last_day_of_prev_month')),
                '6_months': handle_chart_product_tags(team, _date.get('start_6_months'),
                                                      _date.get('last_day_of_prev_month')),
                '12_months': handle_chart_product_tags(team, _date.get('start_12_months'),
                                                       _date.get('last_day_of_prev_month')),
                # 'all_time': handle_chart_product_type(team, all_time=True),
            }
        data_cache = json.dumps(data_json)
        try:
            obj, created = KDPCache.objects.update_or_create(name='chart_product_tags_v2',
                                                             defaults={'name': 'chart_product_tags_v2',
                                                                       'cache': data_cache,
                                                                       'updated': date.today()}, )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Product Tags V2 - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating Chart Product Tags V2 - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Product Tags V2 - FAILED - {ex}")


def handle_chart_product_tags(team, start_date="", end_date="", all_time=False):
    obj_all_order = KDPSale.objects.all().order_by("ordered_at")
    data_labels = []
    data_units = []
    data_royalty = []
    total_units = 0
    total_royalty = float(0)
    list_currency = get_currency_model(KDPSale)
    if team == "all_team":
        if all_time:
            list_order = obj_all_order.values(
                "kdp_product_publish__tags__name", "units_sold", "royalty", "currency"
            ).annotate(total_unit=Sum("units_sold"), total_royalty=Sum("royalty"))
        else:
            list_order = (
                obj_all_order.filter(ordered_at__range=(start_date, end_date))
                .values(
                    "kdp_product_publish__tags__name",
                    "units_sold",
                    "royalty",
                    "currency",
                )
                .annotate(total_unit=Sum("units_sold"), total_royalty=Sum("royalty"))
            )
    else:
        if all_time:
            list_order = (
                obj_all_order.filter(kdp_account__team=team)
                .values(
                    "kdp_product_publish__tags__name",
                    "units_sold",
                    "royalty",
                    "currency",
                )
                .annotate(total_unit=Sum("units_sold"), total_royalty=Sum("royalty"))
            )
        else:
            list_order = (
                obj_all_order.filter(
                    kdp_account__team=team, ordered_at__range=(start_date, end_date)
                )
                .values(
                    "kdp_product_publish__tags__name",
                    "units_sold",
                    "royalty",
                    "currency",
                )
                .annotate(total_unit=Sum("units_sold"), total_royalty=Sum("royalty"))
            )

    if not list_order:
        return {
            "data": {
                "units": [0],
                "royalty": [0],
            },
            "labels": ["0"],
            "units": 0,
            "royalty": 0,
        }
    else:
        # Convert to list and calculate total_royalty_USD
        list_order = list(list_order)
        for item in list_order:
            item["total_royalty_USD"] = round(
                item["total_royalty"] / list_currency.get(item["currency"], 1), 2
            )

        # Handle
        df = pandas.DataFrame(list_order)
        result = (
            df.groupby("kdp_product_publish__tags__name")[
                ["total_unit", "total_royalty_USD"]
            ]
            .sum()
            .reset_index()
        )

        for _, row in result.iterrows():
            data_labels.append(row["kdp_product_publish__tags__name"])
            data_units.append(round(row["total_unit"], 2))
            data_royalty.append(round(row["total_royalty_USD"], 2))
            total_units += row["total_unit"]
            total_royalty += row["total_royalty_USD"]

        return {
            "data": {
                "units": data_units,
                "royalty": data_royalty,
            },
            "data_units": {"data": data_units},
            "data_royalty": {"data": data_royalty},
            "labels": data_labels,
            "units": round(total_units, 2),
            "royalty": round(total_royalty, 2),
        }
