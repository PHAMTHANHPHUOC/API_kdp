import csv
from datetime import datetime
import os
import re
from itertools import groupby

from kdp.models import KDPAccountHistory
from newmoon.s3 import upload_to_space
from newmoon.utils import send_csv_export_notification


def run():
    request_username = "admin"

    send_csv_export_notification(
        msg=f"Upload '{request_username}|Resources|Account Histories|Export Old Value CSV' - START"
    )
    filename = f"{request_username}_resources_account_histories_export_old_value_csv_{datetime.now().timestamp()}.csv"

    column = [
        "ID",
        "Oldest Value",
        "Newest Value",
        "All Old Values",
    ]

    # First get all valid change_username records
    username_records = (
        KDPAccountHistory.objects.filter(type="change_username")
        .exclude(account_kdp__isnull=True)
        .order_by("created_at")
    )

    # Function to extract the id number
    def get_pk_number(account_kdp):
        match = re.match(r"^(\d+)-", account_kdp)
        return match.group(1) if match else None

    # Convert queryset to list and sort by prefix number
    records_list = []
    for record in username_records:
        pk = get_pk_number(record.account_kdp)
        if pk:  # Only include records with valid prefix
            records_list.append(
                {
                    "pk": pk,
                    "account_kdp": record.account_kdp,
                    "created_at": record.created_at,
                    "value_old": record.value_old,
                    "value_new": record.value_new,
                }
            )

    # Sort by prefix to group them together
    records_list.sort(key=lambda x: x["pk"])

    with open(filename, "w", newline="") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=column)
        writer.writeheader()

        # Group by prefix and process each group
        for pk, group in groupby(records_list, key=lambda x: x["pk"]):
            group_list = list(group)

            # Get the oldest record in the group
            oldest_record = min(group_list, key=lambda x: x["created_at"])
            newest_record = max(group_list, key=lambda x: x["created_at"])
            print(f"\nID: {pk}:")
            print(f"Oldest Value: {oldest_record['value_old']}")
            print(f"Newest Value: {newest_record['value_new']}:")
            print(
                f"All Old Values: {', '.join(record['value_old'] for record in group_list)}"
            )

            row_dict = {
                "ID": pk,
                "Oldest Value": oldest_record["value_old"],
                "Newest Value": newest_record["value_new"],
                "All Old Values": ", ".join(
                    record["value_old"] for record in group_list
                ),
            }
            writer.writerow(row_dict)

    path = upload_to_space(filename)
    send_csv_export_notification(
        msg=f"Upload '{request_username}|Resources|Account Histories|Export Old Value CSV' - COMPLETED"
    )
    send_csv_export_notification(msg=f"Link Download: {path}")
    os.remove(filename)
