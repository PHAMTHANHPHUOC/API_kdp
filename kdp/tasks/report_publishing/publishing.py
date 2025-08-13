from datetime import date
import json

import pandas
from django.db.models import Count

from newmoon.celery import app
from newmoon.utils import send_noti_telegram
from kdp.models import KDPCache, KDPProductPublish, KDPTeam
from kdp.tasks.report_kdp.payment import drop_down_date


@app.task(name="chart_publishing", queue="hard")
def chart_publishing():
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
            # 'all_time': handle_chart('all_team', all_time=True),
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
                # 'all_time': handle_chart(team, all_time=True),
            }
        data_cache = json.dumps(data_json)
        try:
            obj, created = KDPCache.objects.update_or_create(
                name='chart_publishing_status',
                defaults={'name': 'chart_publishing_status', 'cache': data_cache, 'updated': date.today()},
            )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Publishing - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating Chart Publishing - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Publishing - FAILED - {ex}")


def handle_chart(team, start_date="", end_date="", everyday=False, all_time=False):
    obj_all_product = KDPProductPublish.objects.select_related(
        "kdp_account__team"
    ).all()

    if team == "all_team":
        if all_time:
            list_product = (
                obj_all_product.values("last_edit_date", "status")
                .annotate(total=Count("status"))
                .order_by("last_edit_date")
            )
        else:
            list_product = (
                obj_all_product.filter(last_edit_date__range=(start_date, end_date))
                .values("last_edit_date", "status")
                .annotate(total=Count("status"))
                .order_by("last_edit_date")
            )
    else:
        if all_time:
            list_product = (
                obj_all_product.filter(kdp_account__team=team)
                .values("last_edit_date", "status")
                .annotate(total=Count("status"))
                .order_by("last_edit_date")
            )
        else:
            list_product = (
                obj_all_product.filter(
                    last_edit_date__range=(start_date, end_date), kdp_account__team=team
                )
                .values("last_edit_date", "status")
                .annotate(total=Count("status"))
                .order_by("last_edit_date")
            )

    if not list_product:
        return {
            "data": (
                {"name": "Live", "color": "#28a745", "type": "column", "data": [0]},
                {
                    "name": "In Review",
                    "color": "#C45500",
                    "type": "column",
                    "data": [0],
                },
                {"name": "Blocked", "color": "#dc3545", "type": "column", "data": [0]},
                {"name": "Draft", "color": "#000000", "type": "column", "data": [0]},
                {
                    "name": "Draft unavailable",
                    "color": "#bb19d4",
                    "type": "column",
                    "data": [0],
                },
                {
                    "name": "Draft unpublished",
                    "color": "#fcdb03",
                    "type": "column",
                    "data": [0],
                },
            ),
            "labels": ["0"],
            "live": 0,
            "in_review": 0,
            "blocked": 0,
            "draft": 0,
            "draft_unavailable": 0,
            "draft_unpublished": 0,
        }

    format_date = "%m-%d-%Y" if everyday else "%m-%Y"

    df = pandas.DataFrame(list_product)
    df["last_edit_date"] = pandas.to_datetime(df["last_edit_date"], errors="coerce")
    df["formatted_date"] = df["last_edit_date"].dt.strftime(format_date)

    result = df.pivot_table(
        values="total",
        index="formatted_date",
        columns="status",
        aggfunc="sum",
        fill_value=0,
    ).reset_index()

    data_categories = result["formatted_date"].tolist()
    status_columns = [
        "Live",
        "In Review",
        "Blocked",
        "Draft",
        "Draft unavailable",
        "Draft unpublished",
    ]

    data = {
        status: (
            result[status].tolist()
            if status in result.columns
            else [0] * len(data_categories)
        )
        for status in status_columns
    }
    totals = {status: sum(data[status]) for status in status_columns}

    return {
        "data": (
            {"name": "Live", "type": "bar", "color": "#28a745", "data": data["Live"]},
            {
                "name": "In Review",
                "type": "bar",
                "color": "#C45500",
                "data": data["In Review"],
            },
            {
                "name": "Blocked",
                "type": "bar",
                "color": "#dc3545",
                "data": data["Blocked"],
            },
            {"name": "Draft", "type": "bar", "color": "#000000", "data": data["Draft"]},
            {
                "name": "Draft unavailable",
                "color": "#bb19d4",
                "type": "column",
                "data": data["Draft unavailable"],
            },
            {
                "name": "Draft unpublished",
                "color": "#fcdb03",
                "type": "column",
                "data": data["Draft unpublished"],
            },
        ),
        "labels": data_categories,
        "live": totals["Live"],
        "in_review": totals["In Review"],
        "blocked": totals["Blocked"],
        "draft": totals["Draft"],
        "draft_unavailable": totals["Draft unavailable"],
        "draft_unpublished": totals["Draft unpublished"],
    }
