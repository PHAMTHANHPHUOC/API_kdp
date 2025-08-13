import csv
from datetime import datetime
import os
from django.contrib.auth import get_user_model
from django.db.models import Q
from kdp.filters import KDPSaleFilter
from kdp.models import KDPSale, KDPTeam
from newmoon.celery import app
from newmoon.utils import send_csv_export_notification
from newmoon.s3 import upload_to_space

User = get_user_model()


@app.task(bind=True, name="kdp_sales_sales_export_csv_task", queue="hard")
def kdp_sales_sales_export_csv_task(self, request_user_id, data):
    try:
        request_user = User.objects.get(id=request_user_id)
        send_csv_export_notification(msg=f"Upload '{request_user.username}|KDP Sales|Sales|Export CSV' - START")

        if request_user.is_superuser:
            qs = KDPSale.objects.select_related('kdp_product_publish', 'kdp_account').prefetch_related('kdp_product_publish__related_users', 'kdp_account__assigned_users').order_by("-ordered_at").all()
        else:
            data['user_by'] = request_user.id
            user_team = KDPTeam.objects.filter(Q(leader=request_user) | Q(assigned_users=request_user)).first()
            qs = KDPSale.objects.filter(kdp_account__team=user_team).select_related('kdp_product_publish', 'kdp_account').prefetch_related('kdp_product_publish__related_users', 'kdp_account__assigned_users').order_by("-ordered_at")

        _filter = KDPSaleFilter(data=data, queryset=qs)

        request_username = request_user.username.split("@")[0]
        filename = f"{request_username}_kdp_sales_sales_export_csv_{datetime.now().timestamp()}.csv"

        column = [
            "ORDERED AT",
            "TITLE",
            "ASIN",
            "MARKETPLACE",
            "UNITS SOLD",
            "LISTING PRICE",
            "ROYALTY",
            "CURRENCY",
            "ACCOUNT",
            "TEAM",
            "RELATED USERS",
        ]

        with open(filename, "w", newline="") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=column)

            # Write the header row
            writer.writeheader()

            # Loop through the queryset and write each row to the CSV file
            for item in _filter.qs.iterator(chunk_size=100):
                team_name = item.kdp_account.team.name if item.kdp_account.team else None
                row_dict = {
                    "ORDERED AT": item.ordered_at,
                    "TITLE": str(item.kdp_product_publish.title),
                    "ASIN": item.kdp_product_publish.asin,
                    "MARKETPLACE": item.marketplace,
                    "UNITS SOLD": item.units_sold,
                    "LISTING PRICE": item.listing_price,
                    "ROYALTY": item.royalty,
                    "CURRENCY": item.currency,
                    "ACCOUNT": item.kdp_account.username,
                    "TEAM": team_name,
                    "RELATED USERS": item.kdp_product_publish.related_users
                }
                writer.writerow(row_dict)

        path = upload_to_space(filename)

        send_csv_export_notification(msg=f"Upload '{request_user.username}|KDP Sales|Sales|Export CSV' - COMPLETED")
        send_csv_export_notification(msg=f"Link Download: {path}")
        os.remove(filename)

    except Exception as e:
        send_csv_export_notification(msg=f"Upload '{request_user.username}|KDP Sales|Sales|Export CSV' - ERROR: {e}")
        os.remove(filename)
