from datetime import date
import json
import pandas

from django.db.models import Sum

from newmoon.celery import app
from newmoon.utils import send_noti_telegram
from kdp.tasks.kdp_chart import get_currency_model
from kdp.models import KDPTeam, KDPCache, KDPSale
from .payment import drop_down_date


@app.task(name="chart_general_status_unitsold", queue="hard")
def chart_general_status_unitsold():
    try:
        _date = drop_down_date()
        data_json = {'all_team': {
            '2_weeks': handle_chart('all_team', _date.get('2_weeks'), _date.get('today'), everyday=True),
            'last_30_days': handle_chart('all_team', _date.get('30_days'), _date.get('today'),everyday=True),
            'this_month': handle_chart('all_team', _date.get('this_month'), _date.get('today'), everyday=True),
            'last_month': handle_chart('all_team', _date.get('last_month'), _date.get('last_day_of_prev_month'), everyday=True),
            '3_months': handle_chart('all_team', _date.get('start_3_months'), _date.get('last_day_of_prev_month')),
            '6_months': handle_chart('all_team', _date.get('start_6_months'), _date.get('last_day_of_prev_month')),
            '12_months': handle_chart('all_team', _date.get('start_12_months'), _date.get('last_day_of_prev_month')),
            # 'all_time': handle_chart('all_team', all_time=True),
        }}

        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                '2_weeks': handle_chart(team, _date.get('2_weeks'), _date.get('today'), everyday=True),
                'last_30_days': handle_chart(team, _date.get('30_days'), _date.get('today'),everyday=True),
                'this_month': handle_chart(team, _date.get('this_month'), _date.get('today'), everyday=True),
                'last_month': handle_chart(team, _date.get('last_month'), _date.get('last_day_of_prev_month'), everyday=True),
                '3_months': handle_chart(team, _date.get('start_3_months'), _date.get('last_day_of_prev_month')),
                '6_months': handle_chart(team, _date.get('start_6_months'), _date.get('last_day_of_prev_month')),
                '12_months': handle_chart(team, _date.get('start_12_months'), _date.get('last_day_of_prev_month')),
                # 'all_time': handle_chart_sale_refund_royalty(team, all_time=True),
            }
        data_cache = json.dumps(data_json)
        try:
            obj, created = KDPCache.objects.update_or_create(
                name='chart_general_product_status_v2',
                defaults={'name': 'chart_general_product_status_v2', 'cache': data_cache, 'updated': date.today()},
            )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart General Product Status V2 - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating Chart General Product Status V2 - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart General Product Status V2 - FAILED - {ex}")


def handle_chart(team, start_date="", end_date="", everyday=False, all_time=False):
    obj_all_order = KDPSale.objects.all().order_by("ordered_at")
    list_currency = get_currency_model(KDPSale)
    data_labels = []
    data_sold_live = []
    data_royalty_live = []
    data_sold_die = []
    data_royalty_die = []

    if team == "all_team":
        if all_time:
            list_order_live = (
                obj_all_order.filter(kdp_account__status="active")
                .values("ordered_at", "units_sold", "currency", "royalty")
                .annotate(total_units_sold_live=Sum("units_sold"))
            )

            list_order_die = (
                obj_all_order.exclude(kdp_account__status="active")
                .values("ordered_at", "units_sold", "currency", "royalty")
                .annotate(total_units_sold_die=Sum("units_sold"))
            )
        else:
            list_order_live = (
                obj_all_order.filter(
                    kdp_account__status="active",
                    ordered_at__range=(start_date, end_date),
                )
                .values("ordered_at", "units_sold", "currency", "royalty")
                .annotate(total_units_sold_live=Sum("units_sold"))
            )

            list_order_die = (
                obj_all_order.filter(ordered_at__range=(start_date, end_date))
                .exclude(kdp_account__status="active")
                .values("ordered_at", "units_sold", "currency", "royalty")
                .annotate(total_units_sold_die=Sum("units_sold"))
            )
    else:
        if all_time:
            list_order_live = (
                obj_all_order.filter(
                    kdp_account__status="active", kdp_account__team=team
                )
                .values("ordered_at", "units_sold", "currency", "royalty")
                .annotate(total_units_sold_live=Sum("units_sold"))
            )

            list_order_die = (
                obj_all_order.filter(kdp_account__team=team)
                .exclude(kdp_account__status="active")
                .values("ordered_at", "units_sold", "currency", "royalty")
                .annotate(total_units_sold_die=Sum("units_sold"))
            )

        else:
            list_order_live = (
                obj_all_order.filter(
                    kdp_account__status="active",
                    kdp_account__team=team,
                    ordered_at__range=(start_date, end_date),
                )
                .values("ordered_at", "units_sold", "currency", "royalty")
                .annotate(total_units_sold_live=Sum("units_sold"))
            )

            list_order_die = (
                obj_all_order.filter(
                    kdp_account__team=team, ordered_at__range=(start_date, end_date)
                )
                .exclude(kdp_account__status="active")
                .values("ordered_at", "units_sold", "currency", "royalty")
                .annotate(total_units_sold_die=Sum("units_sold"))
            )

    if everyday:
        format_date = "%m-%d-%Y"
    else:
        format_date = "%m-%Y"

    if list_order_live and list_order_die:
        # Live
        for item in list_order_live:
            item["total_royalty_USD_live"] = round(
                item["royalty"] / list_currency.get(item["currency"]), 2
            )

        # Handle
        df_live = pandas.DataFrame(list_order_live)
        df_live["ordered_at"] = pandas.to_datetime(
            df_live["ordered_at"], errors="coerce"
        )
        result_live = (
            df_live.groupby(df_live["ordered_at"].dt.strftime(format_date))
            .agg({"total_units_sold_live": "sum", "total_royalty_USD_live": "sum"})
            .reset_index()
        )

        # Die
        for item in list_order_die:
            item["total_royalty_USD_die"] = round(
                item["royalty"] / list_currency.get(item["currency"]), 2
            )

        # Handle
        df_die = pandas.DataFrame(list_order_die)
        df_die["ordered_at"] = pandas.to_datetime(df_die["ordered_at"], errors="coerce")
        result_die = (
            df_die.groupby(df_die["ordered_at"].dt.strftime(format_date))
            .agg({"total_units_sold_die": "sum", "total_royalty_USD_die": "sum"})
            .reset_index()
        )

        result = result_live.merge(result_die, on="ordered_at", how="left").fillna(0)

        for _, item in result.iterrows():
            data_labels.append(item["ordered_at"])
            data_sold_live.append(item["total_units_sold_live"])
            data_royalty_live.append(round(item["total_royalty_USD_live"], 2))
            data_sold_die.append(item["total_units_sold_die"])
            data_royalty_die.append(round(item["total_royalty_USD_die"], 2))

    elif list_order_live and not list_order_die:
        # Live
        for item in list_order_live:
            item["total_royalty_USD_live"] = round(
                item["royalty"] / list_currency.get(item["currency"]), 2
            )

        # Handle
        df_live = pandas.DataFrame(list_order_live)
        df_live["ordered_at"] = pandas.to_datetime(
            df_live["ordered_at"], errors="coerce"
        )
        result = (
            df_live.groupby(df_live["ordered_at"].dt.strftime(format_date))
            .agg({"total_units_sold_live": "sum", "total_royalty_USD_live": "sum"})
            .reset_index()
        )

        for _, item in result.iterrows():
            data_labels.append(item["ordered_at"])
            data_sold_live.append(item["total_units_sold_live"])
            data_royalty_live.append(round(item["total_royalty_USD_live"], 2))
            data_sold_die.append(0)
            data_royalty_die.append(0)

    elif not list_order_live and list_order_die:
        # Die
        for item in list_order_die:
            item["total_royalty_USD_die"] = round(
                item["royalty"] / list_currency.get(item["currency"]), 2
            )

        # Handle
        df_die = pandas.DataFrame(list_order_die)
        df_die["ordered_at"] = pandas.to_datetime(df_die["ordered_at"], errors="coerce")
        result = (
            df_die.groupby(df_die["ordered_at"].dt.strftime(format_date))
            .agg({"total_units_sold_die": "sum", "total_royalty_USD_die": "sum"})
            .reset_index()
        )

        for _, item in result.iterrows():
            data_labels.append(item["ordered_at"])
            data_sold_live.append(0)
            data_royalty_live.append(0)
            data_sold_die.append(item["total_units_sold_die"])
            data_royalty_die.append(round(item["total_royalty_USD_die"], 2))

    else:
        return {
            "data": (
                {"name": "Sold Die", "color": "#db2612", "type": "line", "data": [0]},
                {"name": "Sold Live", "color": "#12c93d", "type": "line", "data": [0]},
                {
                    "name": "Royalty Die",
                    "color": "#ff9999",
                    "type": "column",
                    "data": [0],
                },
                {
                    "name": "Royalty Live",
                    "color": "#4affe4",
                    "type": "column",
                    "data": [0],
                },
            ),
            "labels": ["0"],
        }

    return {
        "data": (
            {
                "name": "Sold Die",
                "color": "#db2612",
                "type": "line",
                "data": data_sold_die,
            },
            {
                "name": "Sold Live",
                "color": "#12c93d",
                "type": "line",
                "data": data_sold_live,
            },
            {
                "name": "Royalty Die",
                "color": "#ff9999",
                "type": "column",
                "data": data_royalty_die,
            },
            {
                "name": "Royalty Live",
                "color": "#4affe4",
                "type": "column",
                "data": data_royalty_live,
            },
        ),
        "labels": data_labels,
    }
