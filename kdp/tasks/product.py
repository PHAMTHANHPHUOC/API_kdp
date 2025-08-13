from datetime import datetime
import arrow
import csv
import os
from django.contrib.auth import get_user_model

from kdp.filters import KDPProductFilter
from kdp.models import KDPProduct
from newmoon.celery import app
from newmoon.s3 import upload_to_space
from newmoon.utils import send_csv_export_notification


User = get_user_model()


@app.task(bind=True, name="kdp_product_export_csv_task", queue="hard")
def kdp_product_export_csv_task(self, request_user_id, data):
    try:
        request_user = User.objects.get(id=request_user_id)
        send_csv_export_notification(msg=f"Upload '{request_user.username}|KDP|Products|Export CSV' - START")

        qs = KDPProduct.objects.order_by("-created_at").select_related('kdp_account', 'book_type', 'niche').prefetch_related('related_users', 'tags').all()
        _filter = KDPProductFilter(data=data, queryset=qs)

        request_username = request_user.username.split("@")[0]
        filename = f"{request_username}_kdp_product_export_csv_{datetime.now().timestamp()}.csv"

        column = [
            "PUBLISH DATE",
            "TITLE",
            "ASIN",
            "ISBN",
            "TYPE",
            "STATUS",
            "IMAGE URL",
            "AUTHOR",
            "KDP ACCOUNT",
            "TOTAL UNITS SOLD",
            "TOTAL ROYALTY",
        ]

        with open(filename, "w", newline="") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=column)

            # Write the header row
            writer.writeheader()

            # Loop through the queryset and write each row to the CSV file
            for item in _filter.qs.iterator(chunk_size=100):
                if item.kdp_account:
                    acc = item.kdp_account.username
                else:
                    acc = ""
                if item.publish_date:
                    edit_date = arrow.get(item.publish_date).format("YYYY-MM-DD")
                else:
                    edit_date = ""
                row_dict = {
                    "PUBLISH DATE": edit_date,
                    "TITLE": item.title,
                    "ASIN": item.asin,
                    "ISBN": f"'{item.isbn}",
                    "TYPE": item.type,
                    "STATUS": item.status,
                    "IMAGE URL": item.image_url,
                    "AUTHOR": item.author,
                    "KDP ACCOUNT": acc,
                    "TOTAL UNITS SOLD": item.total_units_sold,
                    "TOTAL ROYALTY": item.total_royalty
                }
                writer.writerow(row_dict)

        path = upload_to_space(filename)

        send_csv_export_notification(msg=f"Upload '{request_user.username}|KDP|Products|Export CSV' - COMPLETED")
        send_csv_export_notification(msg=f"Link Download: {path}")
        os.remove(filename)

    except Exception as e:
        send_csv_export_notification(msg=f"Upload '{request_user.username}|KDP|Products|Export CSV' - ERROR: {e}")
        os.remove(filename)
