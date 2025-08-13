import json
from datetime import date

import pandas
from django.db.models import Count

from kdp.models import KDPCache, KDPProductPublish, KDPTeam
from kdp.tasks.report_kdp.payment import drop_down_date
from newmoon.celery import app
from newmoon.utils import send_noti_telegram


@app.task(name="chart_product_type_publishing", queue="hard")
def chart_product_type_publishing():
    try:
        _date = drop_down_date()
        data_json = {'all_team': {
            '2_weeks': handle_chart('all_team', _date.get('2_weeks'), _date.get('today'), everyday=True),
            'this_month': handle_chart('all_team', _date.get('this_month'), _date.get('today'), everyday=True),
            'last_month': handle_chart('all_team', _date.get('last_month'), _date.get('last_day_of_prev_month'),
                                       everyday=True),
            '3_months': handle_chart('all_team', _date.get('start_3_months'), _date.get('today')),
            '6_months': handle_chart('all_team', _date.get('start_6_months'), _date.get('today')),
            '12_months': handle_chart('all_team', _date.get('start_12_months'), _date.get('today')),
        }}

        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                '2_weeks': handle_chart(team, _date.get('2_weeks'), _date.get('today'), everyday=True),
                'this_month': handle_chart(team, _date.get('this_month'), _date.get('today'), everyday=True),
                'last_month': handle_chart(team, _date.get('last_month'), _date.get('last_day_of_prev_month'),
                                           everyday=True),
                '3_months': handle_chart(team, _date.get('start_3_months'), _date.get('today')),
                '6_months': handle_chart(team, _date.get('start_6_months'), _date.get('today')),
                '12_months': handle_chart(team, _date.get('start_12_months'), _date.get('today')),
            }
        data_cache = json.dumps(data_json)
        try:
            KDPCache.objects.update_or_create(
                name='chart_product_type_publishing',
                defaults={'name': 'chart_product_type_publishing', 'cache': data_cache, 'updated': date.today()},
            )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Product Type Publishing - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating Chart Product Type Publishing - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Product Type Publishing - FAILED - {ex}")


def handle_chart(team, start_date="", end_date="", everyday=False, all_time=False):
    obj_all_product = KDPProductPublish.objects.select_related(
        "kdp_account__team", "book_type"
    ).all()
    data_categories = []

    if team == "all_team":
        if all_time:
            list_product = (
                obj_all_product.values("last_edit_date", "book_type__code")
                .annotate(total=Count("book_type__code"))
                .order_by("last_edit_date")
            )
        else:
            list_product = (
                obj_all_product.filter(last_edit_date__range=(start_date, end_date))
                .values("last_edit_date", "book_type__code")
                .annotate(total=Count("book_type__code"))
                .order_by("last_edit_date")
            )
    else:
        if all_time:
            list_product = (
                obj_all_product.filter(kdp_account__team=team)
                .values("last_edit_date", "book_type__code")
                .annotate(total=Count("book_type__code"))
                .order_by("last_edit_date")
            )
        else:
            list_product = (
                obj_all_product.filter(
                    last_edit_date__range=(start_date, end_date), kdp_account__team=team
                )
                .values("last_edit_date", "book_type__code")
                .annotate(total=Count("book_type__code"))
                .order_by("last_edit_date")
            )

    if not list_product:
        return {
            "data": ({"name": "Coloring", "data": [0]},),
            "labels": ["0"],
        }

    if everyday:
        format_date = "%m-%d-%Y"
    else:
        format_date = "%m-%Y"

    df = pandas.DataFrame(list_product)
    df["last_edit_date"] = pandas.to_datetime(df["last_edit_date"], errors="coerce")
    df["formatted_date"] = df["last_edit_date"].dt.strftime(format_date)

    result = (
        df.groupby(["formatted_date", "book_type__code"])["total"]
        .sum()
        .unstack(fill_value=0)
        .reset_index()
    )

    data_categories = result["formatted_date"].tolist()

    final = []
    for column in result.columns:
        if column != "formatted_date":
            final.append(
                {
                    "name": column,
                    "data": result[column].tolist(),
                    "type": "bar",
                }
            )

    return {"data": final, "labels": data_categories}
