import csv
from datetime import datetime
import os
from django.contrib.auth import get_user_model

from finance.filters import ReceivingBankFilter
from finance.models import ReceivingBank
from kdp.models import KDPAccount
from newmoon.celery import app
from newmoon.s3 import upload_to_space
from newmoon.utils import send_csv_export_notification, send_noti_telegram

User = get_user_model()


@app.task(name="sync_total_accounts_per_bank_number", queue="hard")
def sync_total_accounts_per_bank_number():
    send_noti_telegram(msg=f"Sync Total Accounts Per Bank Number - START")
    banks = ReceivingBank.objects.all()
    for bank in banks:
        bank.kdp_accounts.clear()
        accounts = KDPAccount.objects.filter(bank_number=bank.bank_number)
        if accounts:
            for account in accounts:
                bank.kdp_accounts.add(account)
            bank.total_kdp_account = accounts.count()
            bank.save()
    send_noti_telegram(msg=f"Sync Total Accounts Per Bank Number - COMPLETED")


@app.task(bind=True, name="finance_banks_export_csv_task", queue="hard")
def finance_banks_export_csv_task(self, request_user_id, data):
    try:
        request_user = User.objects.get(id=request_user_id)
        send_csv_export_notification(
            msg=f"Upload '{request_user.username}|Finance|Banks|Export CSV' - START"
        )
        
        qs = ReceivingBank.objects.order_by("-created_at").all()
        _filter = ReceivingBankFilter(data=data, queryset=qs)

        request_username = request_user.username.split("@")[0]
        filename = f"{request_username}_finance_banks_export_csv_{datetime.now().timestamp()}.csv"

        column = ["ID", "PROVIDER", "EMAIL", "USED BY", "CURRENCY", "BANK NAME", "BANK ADDRESS", "ROUTING",
                  "BANK NUMBER", "BANK TYPE", "BENEFICIARY NAME", "COUNTRY", "IBAN", "BIC", "KDP ACCOUNTS",
                  "TOTAL KDP ACCOUNT"]

        with open(filename, "w", newline="") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=column)

            # Write the header row
            writer.writeheader()

            # Loop through the queryset and write each row to the CSV file
            for obj in _filter.qs.iterator(chunk_size=100):
                kdp_accounts = ",".join([obj_acc.username for obj_acc in obj.kdp_accounts.all()])
                if obj.service:
                    provider = obj.service.provider
                    email = obj.service.email
                    used_by = obj.service.used_by.username
                else:
                    provider, email, used_by = ''

                row_dict = {
                    "ID": obj.id,
                    "PROVIDER": provider,
                    "EMAIL": email,
                    "USED BY": used_by,
                    "CURRENCY": obj.currency if obj.currency else '',
                    "BANK NAME": obj.bank_name if obj.bank_name else '',
                    "BANK ADDRESS": obj.bank_address if obj.bank_address else '',
                    "ROUTING": f"'{obj.routing}",
                    "BANK NUMBER": f"'{obj.bank_number}",
                    "BANK TYPE": obj.bank_type if obj.bank_type else '',
                    "BENEFICIARY NAME": obj.beneficiary_name if obj.beneficiary_name else '',
                    "COUNTRY": obj.bank_country if obj.bank_country else '',
                    "IBAN": obj.iban if obj.iban else '',
                    "BIC": obj.bic if obj.bic else '',
                    "KDP ACCOUNTS": kdp_accounts,
                    "TOTAL KDP ACCOUNT": obj.total_kdp_account,
                }
                writer.writerow(row_dict)

        path = upload_to_space(filename)

        send_csv_export_notification(
            msg=f"Upload '{request_user.username}|Finance|Banks|Export CSV' - COMPLETED"
        )
        send_csv_export_notification(msg=f"Link Download: {path}")
        os.remove(filename)

    except Exception as e:
        send_csv_export_notification(
            msg=f"Upload '{request_user.username}|Finance|Banks|Export CSV' - ERROR: {e}"
        )
        os.remove(filename)