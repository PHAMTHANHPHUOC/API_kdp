import json
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta

import pandas

from newmoon.celery import app
from newmoon.utils import send_noti_telegram
from kdp.models import KDPPayment, KDPTeam, KDPCache
from kdp.tasks.kdp_chart import get_currency_model


def drop_down_date():
    today = date.today()
    seven_days = (date.today() - timedelta(days=7)).isoformat()
    two_weeks = (date.today() - timedelta(days=14)).isoformat()
    last_day_of_prev_month = today.replace(day=1) - timedelta(days=1)
    this_months = today.replace(day=1)
    last_months = today.replace(day=1) - timedelta(days=last_day_of_prev_month.day)
    start_3_months = (
        today.replace(day=1)
        - timedelta(days=last_day_of_prev_month.day)
        - relativedelta(months=2)
    )
    start_6_months = (
        today.replace(day=1)
        - timedelta(days=last_day_of_prev_month.day)
        - relativedelta(months=5)
    )
    start_12_months = (
        today.replace(day=1)
        - timedelta(days=last_day_of_prev_month.day)
        - relativedelta(months=11)
    )
    last_30_days = (date.today() - timedelta(days=30)).isoformat()

    _date = {
        "today": today,
        "7_days": seven_days,
        "2_weeks": two_weeks,
        "30_days": last_30_days,
        "this_month": this_months,
        "last_day_of_prev_month": last_day_of_prev_month,
        "last_month": last_months,
        "start_3_months": start_3_months,
        "start_6_months": start_6_months,
        "start_12_months": start_12_months,
    }
    return _date


@app.task(name="chart_payment", queue="hard")
def chart_payment():
    try:
        _date = drop_down_date()
        data_json = {
            "all_team": {
                "2_weeks": handle_chart_payment(
                    "all_team", _date.get("2_weeks"), _date.get("today"), everyday=True
                ),
                "last_30_days": handle_chart_payment(
                    "all_team", _date.get("30_days"), _date.get("today"), everyday=True
                ),
                "this_month": handle_chart_payment(
                    "all_team",
                    _date.get("this_month"),
                    _date.get("today"),
                    everyday=True,
                ),
                "last_month": handle_chart_payment(
                    "all_team",
                    _date.get("last_month"),
                    _date.get("last_day_of_prev_month"),
                    everyday=True,
                ),
                "3_months": handle_chart_payment(
                    "all_team",
                    _date.get("start_3_months"),
                    _date.get("last_day_of_prev_month"),
                ),
                "6_months": handle_chart_payment(
                    "all_team",
                    _date.get("start_6_months"),
                    _date.get("last_day_of_prev_month"),
                ),
                "12_months": handle_chart_payment(
                    "all_team",
                    _date.get("start_12_months"),
                    _date.get("last_day_of_prev_month"),
                ),
                # 'all_time': handle_chart_payment('all_team', all_time=True),
            }
        }

        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                "2_weeks": handle_chart_payment(
                    team, _date.get("2_weeks"), _date.get("today"), everyday=True
                ),
                "last_30_days": handle_chart_payment(
                    team, _date.get("30_days"), _date.get("today"), everyday=True
                ),
                "this_month": handle_chart_payment(
                    team, _date.get("this_month"), _date.get("today"), everyday=True
                ),
                "last_month": handle_chart_payment(
                    team,
                    _date.get("last_month"),
                    _date.get("last_day_of_prev_month"),
                    everyday=True,
                ),
                "3_months": handle_chart_payment(
                    team,
                    _date.get("start_3_months"),
                    _date.get("last_day_of_prev_month"),
                ),
                "6_months": handle_chart_payment(
                    team,
                    _date.get("start_6_months"),
                    _date.get("last_day_of_prev_month"),
                ),
                "12_months": handle_chart_payment(
                    team,
                    _date.get("start_12_months"),
                    _date.get("last_day_of_prev_month"),
                ),
                # 'all_time': handle_chart_payment(team, all_time=True),
            }
        data_cache = json.dumps(data_json)
        try:
            obj, created = KDPCache.objects.update_or_create(
                name="chart_payment_v2",
                defaults={
                    "name": "chart_payment_v2",
                    "cache": data_cache,
                    "updated": date.today(),
                },
            )
        except Exception as e:
            send_noti_telegram(
                msg=f"Calculating Chart Payment V2 - FAILED - update cache - {e}"
            )
        send_noti_telegram(msg="Calculating Chart Payment V2 - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Payment V2 - FAILED - {ex}")


def handle_chart_payment(
    team, start_date="", end_date="", everyday=False, all_time=False
):
    obj_all_payment = KDPPayment.objects.select_related("kdp_account__team").all()
    data_categories = []
    data_paid = []
    data_pending = []
    data_failed = []
    total_paid = 0
    total_pending = 0
    total_failed = 0
    if team == "all_team":
        if all_time:
            list_payment = obj_all_payment.values(
                "payment_date", "status", "currency", "currency_rate", "payout_amount"
            ).order_by("payment_date")
        else:
            list_payment = (
                obj_all_payment.filter(payment_date__range=(start_date, end_date))
                .values(
                    "payment_date",
                    "status",
                    "currency",
                    "currency_rate",
                    "payout_amount",
                )
                .order_by("payment_date")
            )
    else:
        if all_time:
            list_payment = (
                obj_all_payment.filter(kdp_account__team=team)
                .values(
                    "payment_date",
                    "status",
                    "currency",
                    "currency_rate",
                    "payout_amount",
                )
                .order_by("payment_date")
            )
        else:
            list_payment = (
                obj_all_payment.filter(
                    payment_date__range=(start_date, end_date), kdp_account__team=team
                )
                .values(
                    "payment_date",
                    "status",
                    "currency",
                    "currency_rate",
                    "payout_amount",
                )
                .order_by("payment_date")
            )

    if not list_payment:
        return {
            "data": (
                {"name": "Paid", "color": "#28a745", "type": "column", "data": [0]},
                {"name": "Pending", "color": "#ffc107", "type": "column", "data": [0]},
                {"name": "Failed", "color": "#DC3544", "type": "column", "data": [0]},
            ),
            "labels": ["0"],
            "paid": 0,
            "pending": 0,
            "failed": 0,
        }
    else:
        if everyday:
            format_date = "%m-%d-%Y"
        else:
            format_date = "%m-%Y"

        list_currency = get_currency_model(KDPPayment)

        for payment in list_payment:
            if payment["status"] in ["Pending", "Freeze", "Appeal", "Resolved"]:
                payment["total"] = round(
                    payment["payout_amount"] / list_currency.get(payment["currency"]), 2
                )
            elif payment["status"] in ["Paid", "Failed"]:
                payment["total"] = round(
                    payment["payout_amount"]
                    / list_currency.get(payment["currency_rate"]),
                    2,
                )

        df = pandas.DataFrame(list_payment).get(["payment_date", "status", "total"])
        df["payment_date"] = pandas.to_datetime(df["payment_date"], errors="coerce")

        # Sort the DataFrame by date
        df = df.sort_values("payment_date")

        result = (
            df.groupby([df["payment_date"].dt.strftime(format_date), "status"])["total"]
            .sum()
            .unstack(fill_value=0)
            .reset_index()
        )

        # Sort the result by date again
        result["date_for_sort"] = pandas.to_datetime(
            result["payment_date"], format=format_date
        )
        result = result.sort_values("date_for_sort")
        result = result.drop("date_for_sort", axis=1)

        result = result.rename(columns={"payment_date": "payment_date"}).to_dict(
            "records"
        )

        for item in result:
            if item.get("payment_date"):
                data_categories.append(item.get("payment_date"))
            if not item.get("Paid") or item.get("Paid") != item.get("Paid"):
                data_paid.append(0)
            else:
                data_paid.append(round(item.get("Paid"), 2))
                total_paid += item.get("Paid")

            if item.get("Pending"):
                if item.get("Pending") != item.get("Pending"):
                    data_pending.append(0)
                else:
                    data_pending.append(round(item.get("Pending"), 2))
                    total_pending += item.get("Pending")
            else:
                data_pending.append(0)
            if not item.get("Failed") or item.get("Failed") != item.get("Failed"):
                data_failed.append(0)
            else:
                data_failed.append(round(item.get("Failed"), 2))
                total_failed += item.get("Failed")
        return {
            "data": (
                {
                    "name": "Paid",
                    "color": "#28a745",
                    "type": "column",
                    "data": data_paid,
                },
                {
                    "name": "Pending",
                    "color": "#ffc107",
                    "type": "column",
                    "data": data_pending,
                },
                {
                    "name": "Failed",
                    "color": "#DC3544",
                    "type": "column",
                    "data": data_failed,
                },
            ),
            "labels": data_categories,
            "paid": round(total_paid, 2),
            "pending": round(total_pending, 2),
            "failed": round(total_failed, 2),
        }
