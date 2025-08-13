import csv
from datetime import datetime
import os
import re

import arrow
from contextlib import closing
import requests
from django.contrib.auth import get_user_model

from finance.filters import TransactionFilter
from newmoon.celery import app
from finance.models import ReceivingBank, TransactionUpload, Transaction
from newmoon.s3 import upload_to_space
from newmoon.utils import send_csv_export_notification, send_noti_telegram
from kdp.models import KDPPayment, KDPAccount


User = get_user_model()

@app.task(name="read_transaction_csv", queue="hard")
def read_transaction_csv():
    send_noti_telegram(msg="read_transaction_csv - START")
    for obj_upload in TransactionUpload.objects.filter(status="pending"):
        try:
            url = obj_upload.upload_file.url
            print(url)
            with closing(requests.get(url, stream=True)) as r:
                f = (line.decode('utf-8') for line in r.iter_lines())
                reader = csv.reader(f)
                is_pingpong = False
                is_payoneer = False
                is_lianlian = False
                is_start = False
                is_error = False
                error = None
                counter = 0
                miss_counter = 0
                for row in reader:
                    counter += 1
                    if not row:
                        miss_counter += 1
                        continue

                    if row[0] == "Time" and is_pingpong == False:
                        is_pingpong = True
                        is_start = True
                    elif row[0] == "Date" and is_payoneer == False:
                        is_payoneer = True
                        is_start = True
                    elif row[0] == "Business Order ID" and is_lianlian == False:
                        is_lianlian = True
                        is_start = True

                    if is_start:
                        if is_pingpong:
                            description = row[8]
                            if "amazon" in description.lower():
                                code = row[3]
                                obj_transaction = Transaction.objects.filter(code=code).first()
                                bank = str(row[4]).replace("'", "")
                                banks = ReceivingBank.objects.filter(bank_number__icontains=bank, service__provider="pingpong")
                                if len(banks) >= 2:
                                    msg = f"{description}, End number banking has multi values"
                                    send_noti_telegram(msg=msg)
                                    obj_service = None
                                    is_error = True
                                    error = msg
                                    break
                                elif len(banks) == 1:
                                    obj_bank = banks[0]
                                    obj_service = banks[0].service
                                else:
                                    msg = f"Pingpong|{description}, not found this bank in system"
                                    send_noti_telegram(msg=msg)
                                    obj_service = None
                                    is_error = True
                                    error = msg
                                    break

                                if obj_transaction is None:
                                    _amount = float(row[2].replace(",", ""))
                                    Transaction.objects.create(
                                        code=code,
                                        service=obj_service,
                                        bank=obj_bank,
                                        received_at=arrow.get(row[0], "YYYY-MM-DD HH:mm:ss").date(),
                                        description=row[8],
                                        amount=_amount,
                                        currency=row[1],
                                        status=row[9].lower()
                                    )

                        elif is_payoneer:
                            description = row[1]
                            if "amazon - " in description.lower():
                                code = str(row[5].strip().strip("'"))
                                obj_transaction = Transaction.objects.filter(code=code).first()
                                if obj_transaction and row[4].lower() == "canceled":
                                    obj_transaction.status = "canceled"
                                    obj_transaction.save()
                                    continue
                                reg = re.findall(r"XX-(\d+)", description)
                                if reg:
                                    end_number_banking = reg[0]
                                    banks = ReceivingBank.objects.filter(bank_number__iendswith=end_number_banking,
                                                                         service__provider="payoneer")
                                    if len(banks) >= 2:
                                        count_account_in_bank = 0
                                        obj_tmp_bank = None
                                        for obj_bank_check in banks:
                                            if obj_bank_check.total_kdp_account >= 1:
                                                count_account_in_bank += 1
                                                obj_tmp_bank = obj_bank_check

                                        if count_account_in_bank == 1 and obj_tmp_bank:
                                            obj_bank = obj_tmp_bank
                                        else:
                                            msg = f"Payoneer|{description}, End number banking has multi values"
                                            send_noti_telegram(msg=msg)
                                            obj_service = None
                                            is_error = True
                                            error = msg
                                            break
                                    elif len(banks) == 1:
                                        obj_bank = banks[0]
                                        obj_service = banks[0].service
                                    else:
                                        msg = f"Payoneer|{description}, not found this bank in system"
                                        send_noti_telegram(msg=msg)
                                        obj_service = None
                                        is_error = True
                                        error = msg
                                        break
                                else:
                                    end_number_banking = None
                                    obj_service = None
                                    # miss_counter += 1
                                    # print(row)

                                if end_number_banking and obj_transaction is None:
                                    _amount = float(row[2].replace(",", ""))
                                    Transaction.objects.create(
                                        code=code,
                                        service=obj_service,
                                        bank=obj_bank,
                                        received_at=arrow.get(row[0], "DD MMM, YYYY").date(),
                                        description=row[1],
                                        amount=_amount,
                                        currency=row[3],
                                        status=row[4].lower()
                                    )
                                else:
                                    miss_counter += 1
                                    print(row)
                        elif is_lianlian:
                            description = row[10]
                            if 'amazon' in description.lower():
                                code = str(row[1].strip().strip("'"))
                                obj_transaction = Transaction.objects.filter(code=code).first()
                                if obj_transaction and row[14].lower() == "canceled":
                                    obj_transaction.status = "canceled"
                                    obj_transaction.save()
                                    continue

                                bank = str(row[12].strip().strip("'"))
                                banks = ReceivingBank.objects.filter(bank_number=bank, service__provider="lian_lian")
                                if len(banks) >= 2:
                                    msg = f"{description}, End number banking has multi values"
                                    send_noti_telegram(msg=msg)
                                    obj_service = None
                                    is_error = True
                                    error = msg
                                    break
                                elif len(banks) == 1:
                                    obj_bank = banks[0]
                                    obj_service = banks[0].service
                                else:
                                    msg = f"Lian Lian|{description}, not found this bank in system"
                                    send_noti_telegram(msg=msg)
                                    obj_service = None
                                    is_error = True
                                    error = msg
                                    break

                                if obj_transaction is None:
                                    _amount = float(row[6].replace(",", "."))
                                    Transaction.objects.create(
                                        code=code,
                                        service=obj_service,
                                        bank=obj_bank,
                                        received_at=arrow.get(row[2], "DD-MMM-YYYY HH:mm:ss").date(),
                                        description=row[10].strip('\t'),
                                        amount=str(_amount),
                                        currency=row[7].strip('\t'),
                                        status=row[14].lower().strip('\t')
                                    )

                if is_error:
                    obj_upload.status = "error"
                    obj_upload.note = error
                    obj_upload.save()
                else:
                    if is_pingpong == False and is_payoneer == False and is_lianlian == False:
                        obj_upload.status = "error"
                        obj_upload.note = "Khong dung format csv Payoneer hoac PingPong hoac Lian Lian"
                        obj_upload.save()
                    elif is_pingpong or is_payoneer or is_lianlian:
                        obj_upload.status = "analyzed"
                        obj_upload.service = obj_service
                        obj_upload.note = ""
                        obj_upload.save()
        except Exception as e:
            send_noti_telegram(msg=f"read_transaction_csv - Error - {e}")
    send_noti_telegram(msg="read_transaction_csv is completed")


@app.task(name="find_kdp_payment", queue="hard")
def find_kdp_payment():
    number_range_error = 5
    amount_range_error = 0.5
    for obj_transaction in Transaction.objects.filter(type="unknown", description__icontains="amazon"):
        has_result = False
        start = arrow.get(obj_transaction.received_at).shift(days=-number_range_error).date()
        end = arrow.get(obj_transaction.received_at).shift(days=number_range_error).date()
        amount_start = obj_transaction.amount - amount_range_error
        amount_end = obj_transaction.amount + amount_range_error
        kdp_payments = KDPPayment.objects.filter(kdp_account__bank_number=obj_transaction.bank.bank_number,
                                                 payout_amount__gte=amount_start, payout_amount__lte=amount_end,
                                                 currency_rate=obj_transaction.currency,
                                                 payment_date__gte=start, payment_date__lte=end, status="Paid",
                                                 finance_status="pending")
        if len(kdp_payments) == 1:
            kdp_payments[0].finance_status = "approved"
            kdp_payments[0].finance_transaction = obj_transaction
            kdp_payments[0].save()
            obj_transaction.type = "kdp"
            obj_transaction.kdp_account = kdp_payments[0].kdp_account
            obj_transaction.save()
            has_result = True
        elif len(kdp_payments) > 1:
            for obj_kdp_payment in kdp_payments:
                if obj_kdp_payment.payout_amount == obj_transaction.amount:
                    obj_kdp_payment.finance_status = "approved"
                    obj_kdp_payment.finance_transaction = obj_transaction
                    obj_kdp_payment.save()
                    obj_transaction.type = "kdp"
                    obj_transaction.kdp_account = obj_kdp_payment.kdp_account
                    obj_transaction.save()
                    has_result = True
                    break
        else:
            kdp_accounts = KDPAccount.objects.filter(bank_number=obj_transaction.bank.bank_number)
            if len(kdp_accounts) == 1:
                obj_transaction.type = "kdp"
                obj_transaction.kdp_account = kdp_accounts[0]
                obj_transaction.save()
                has_result = True
            elif len(kdp_accounts) > 1:
                pass

        if not has_result and obj_transaction.service.provider == "payoneer":
            reg = re.findall(r"\(.+\)", obj_transaction.description)
            if reg:
                account_full_name = reg[0].strip("(").strip(")")
                kdp_accounts = KDPAccount.objects.filter(full_name__iexact=account_full_name)
                if len(kdp_accounts) == 1:
                    obj_transaction.type = "kdp"
                    obj_transaction.kdp_account = kdp_accounts[0]
                    obj_transaction.save()
                else:
                    pass

        if not has_result and obj_transaction.bank.total_kdp_account:
            obj_transaction.type = "kdp"
            obj_transaction.kdp_account = obj_transaction.bank.kdp_accounts.first()
            obj_transaction.save()
    send_noti_telegram(msg=f"Find KDP Payment - COMPLETED")


@app.task(bind=True, name="finance_transactions_export_csv_task", queue="hard")
def finance_transactions_export_csv_task(self, request_user_id, data):
    try:
        request_user = User.objects.get(id=request_user_id)
        send_csv_export_notification(msg=f"Upload '{request_user.username}|Finance|Transactions|Export CSV' - START")

        qs = Transaction.objects.select_related('service', 'kdp_account').order_by("-created_at").all()
        _filter = TransactionFilter(data=data, queryset=qs)

        request_username = request_user.username.split("@")[0]
        filename = f"{request_username}_finance_transactions_export_csv_{datetime.now().timestamp()}.csv"

        column = [
            "CODE",
            "DESCRIPTION",
            "BANK",
            "AMOUNT",
            "CURRENCY",
            "SERVICE",
            "RECEIVED AT",
            "STATUS",
            "TYPE",
            "KDP ACCOUNT",
            "TEAM",
        ]

        with open(filename, "w", newline="") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=column)

            # Write the header row
            writer.writeheader()

            # Loop through the queryset and write each row to the CSV file
            for item in _filter.qs.iterator(chunk_size=100):
                if item.kdp_account:
                    team = item.kdp_account.team if item.kdp_account.team else ''
                else:
                    team = ''

                row_dict = {
                    "CODE": f"'{item.code}",
                    "DESCRIPTION": f'"{item.description}"',
                    "BANK": f"'{item.bank}" if item.bank else '',
                    "AMOUNT": f"{item.amount}",
                    "CURRENCY": item.currency,
                    "SERVICE": item.service,
                    "RECEIVED AT": arrow.get(item.received_at).format("YYYY-MM-DD"),
                    "STATUS": item.status,
                    "TYPE": item.type,
                    "KDP ACCOUNT": item.kdp_account if item.kdp_account else '',
                    "TEAM": team
                }
                writer.writerow(row_dict)

        path = upload_to_space(filename)

        send_csv_export_notification(msg=f"Upload '{request_user.username}|Finance|Transactions|Export CSV' - COMPLETED")
        send_csv_export_notification(msg=f"Link Download: {path}")
        os.remove(filename)

    except Exception as e:
        send_csv_export_notification(msg=f"Upload '{request_user.username}|Finance|Transactions|Export CSV' - ERROR: {e}")
        os.remove(filename)
