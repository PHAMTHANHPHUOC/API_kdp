import csv
import datetime
import os

import gspread
import pandas as pd
from dateutil.relativedelta import relativedelta
from oauth2client.service_account import ServiceAccountCredentials
from slugify import slugify

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Q, Sum
from django.utils import timezone

from browser.models import FingerBrowser
from finance.models import ReceivingBank
from kdp.filters import KDPAccountFilter, KDPManageAccountFilter
from kdp.models import (
    KDPAccount,
    KDPAccountHistory,
    KDPPayment,
    KDPSale,
    KDPTag,
    KDPTeam,
)
from kdp.tasks.kdp_chart import get_currency_model
from newmoon.celery import app
from newmoon.s3 import upload_to_space
from newmoon.utils import send_csv_export_notification, send_noti_telegram

User = get_user_model()


def should_be_in_gpm(key, value):
    """
    Recursively check if a key/value pair should be in gpm_finger_info
    """
    if key in ["gpm", "gpm_define"]:
        return True

    if isinstance(value, dict):
        return any(should_be_in_gpm(k, v) for k, v in value.items())

    return False


def process_finger_info(finger_info):
    """
    Process finger info and return gpm and tnm dictionaries
    """
    if not finger_info:
        return None, None

    gpm_finger_info = {}
    tnm_finger_info = {}

    # Process each top-level key in finger_info
    for key, value in finger_info.items():
        if should_be_in_gpm(key, value):
            gpm_finger_info[key] = value
        else:
            tnm_finger_info[key] = value

    # Return None if empty
    return (
        gpm_finger_info if gpm_finger_info else None,
        tnm_finger_info if tnm_finger_info else None,
    )


@app.task(bind=True, name="import_account_kdp_csv", queue="hard")
def import_account_kdp_csv(self, file_data, username):
    data_csv = csv.DictReader(file_data.splitlines())
    _count_success = 0
    _count_fail = 0
    _names_fail = ""
    user = User.objects.get(username__exact=username)

    # Handle import
    for column in data_csv:
        try:
            if column["eoffice_id"]:
                obj_exist_kdp = KDPAccount.objects.filter(
                    username=column["username"].strip().lower()
                ).first()
                obj_browser = FingerBrowser.objects.filter(
                    id=column["eoffice_id"]
                ).first()

                if obj_browser and not obj_exist_kdp:
                    obj_exist_kdp_browser = KDPAccount.objects.filter(
                        browser=obj_browser
                    ).first()

                    if not obj_exist_kdp_browser:
                        # Process finger info before creating account
                        gpm_info, tnm_info = process_finger_info(
                            obj_browser.finger_info
                        )

                        obj_account = KDPAccount.objects.create(
                            user=user,
                            username=column["username"].strip().lower(),
                            password=column["password"].strip(),
                            download_sale_version=0,
                            note=column["note"],
                            status="active",
                            bank_number=column["bank_number"].strip().strip("'"),
                            google_2fa=column["google_2fa"].strip(),
                            browser=obj_browser,
                            gpm_finger_info=gpm_info,
                            tnm_finger_info=tnm_info,
                        )

                        obj_account.assigned_users.add(user)

                        try:
                            if column["tags"]:
                                tags = column["tags"].split(",")
                                for tag in tags:
                                    slug = slugify(tag)
                                    if KDPTag.objects.filter(slug=slug).exists():
                                        obj_tag = KDPTag.objects.get(slug=slug)
                                    else:
                                        obj_tag = KDPTag.objects.create(
                                            name=tag, slug=slug
                                        )
                                    obj_account.tags.add(obj_tag)
                        except:
                            pass

                        _count_success += 1
                    else:
                        _count_fail += 1
                        _names_fail += (
                            column["username"] + "- Browser already exist" + ","
                        )
                else:
                    _count_fail += 1
                    _names_fail += (
                        column["username"] + "- KDP Account already exist" + ","
                    )
        except Exception as e:
            _names_fail += f"{column['eoffice_id']} -{column['username']} - {e} ,"
            _count_fail += 1

    send_noti_telegram(msg=f"import_account_kdp_csv: COMPLETED")

    return f"{_count_success},{_count_fail},{_names_fail}"


@app.task(name="kdp_scan_finance_bank", queue="hard")
def kdp_scan_finance_bank():
    for obj_account in KDPAccount.objects.filter(finance_bank__isnull=True):
        if obj_account.bank_number:
            obj_bank = ReceivingBank.objects.filter(bank_number=obj_account.bank_number).order_by('-created_at').first()
            if obj_bank:
                obj_account.finance_bank = obj_bank
                obj_account.save()
    send_noti_telegram(msg=f"kdp_scan_finance_bank: COMPLETED")


@app.task(bind=True, name="import_kdp_account_ggsheet", queue="hard")
def import_kdp_account_ggsheet(self, sheets_id, sheet_name, user_create):
    _count_success = 0
    _count_fail = 0
    _names_fail = ''
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
    gc = gspread.authorize(creds)
    spreadsheet_id = sheets_id
    wks = gc.open_by_key(spreadsheet_id)
    worksheet = wks.worksheet(sheet_name)
    records = worksheet.get_all_records()
    for item in records:
        eoffice_id = item.get('eoffice_id', None)
        firebase_id = item.get('firebase_id', None)
        profile_name = item.get('profile_name', None)
        username = item.get('username', None)
        password = item.get('password', None)
        google_2fa = item.get('google_2fa', None)
        bank_number = item.get('bank_number', None)
        tags = item.get('tags', None)
        note = item.get('note', None)
        mailfw = item.get('mailfw', None)

        user = User.objects.get(username__exact=user_create)

        # check exists
        try:
            if username:
                obj_exist_kdp = KDPAccount.objects.filter(username=str(username).strip().lower()).first()
                obj_browser = FingerBrowser.objects.filter(id=eoffice_id).first()
                if obj_browser and not obj_exist_kdp:
                    obj_exist_kdp_browser = KDPAccount.objects.filter(browser=obj_browser).first()
                    if not obj_exist_kdp_browser:
                        obj_account = KDPAccount.objects.create(
                            user=user,
                            username=str(username).strip().lower(),
                            password=str(password).strip(),
                            download_sale_version=0,
                            note=note,
                            status='active',
                            bank_number=str(bank_number).strip().strip("'"),
                            google_2fa=str(google_2fa).strip(),
                            browser=obj_browser,
                            email_forward=str(mailfw).strip(),
                        )
                        obj_account.assigned_users.add(user)

                        try:
                            if tags:
                                tags = tags.split(",")
                                for tag in tags:
                                    slug = slugify(tag)
                                    if KDPTag.objects.filter(slug=slug).exists():
                                        obj_tag = KDPTag.objects.get(slug=slug)
                                    else:
                                        obj_tag = KDPTag.objects.create(name=tag, slug=slug)
                                    obj_account.tags.add(obj_tag)
                        except:
                            pass
                        _count_success += 1
                    else:
                        _count_fail += 1
                        _names_fail += username + '- Browser already exist' + ','
                else:
                    _count_fail += 1
                    _names_fail += username + '- KDP Account already exist' + ','
        except Exception as e:
            _names_fail += f"{eoffice_id} -{username} - {e} ,"
            _count_fail += 1
    return f"{_count_success},{_count_fail},{_names_fail}"


@app.task(name="account_status_activity", queue="hard")
def account_status_activity():
    today = datetime.date.today()
    all_obj_acc = KDPAccount.objects.all()
    for obj_acc in all_obj_acc:
        if obj_acc.activity_status:
            obj_acc.activity_status[f'{today}'] = obj_acc.status
            obj_acc.save()
        else:
            obj_acc.activity_status = {f'{today}': obj_acc.status}
            obj_acc.save()


@app.task(bind=True, name="assign_accounts_to_users", queue="hard")
def assign_accounts_to_users(self, request_user_id, data, txt_user_ids):
    send_noti_telegram(msg="Assign Accounts To Users - START")

    try:
        user = User.objects.get(id=request_user_id)
        if user.is_superuser or user.role == 'leader':
            qs = KDPAccount.objects.order_by("-created_at").all()
        else:
            qs = KDPAccount.objects.order_by("-created_at").filter(Q(user=user))

        _filter = KDPAccountFilter(data=data, queryset=qs)
        user_ids = [int(t) for t in txt_user_ids.split(",")]

        for obj_account in _filter.qs:
            for user_id in user_ids:
                obj_account.assigned_users.add(user_id)
                user_history = User.objects.filter(id=user_id).first()
                if user_history:
                    try:
                        obj_team = KDPTeam.objects.get(leader=user_history)
                        if obj_account.team and not obj_account.team.leader == user_history:
                            obj_account.assigned_users.remove(obj_account.team.leader)
                            KDPAccountHistory.objects.create(edited_by=user, action='delete',
                                                            account_kdp=f"{obj_account.id}-{obj_account.username}",
                                                            type='change_assign_user',
                                                            value_old=f'{obj_account.team.leader.id}-{obj_account.team.leader.username}')
                        obj_account.team = obj_team
                        obj_account.save()
                    except KDPTeam.DoesNotExist:
                        pass
                KDPAccountHistory.objects.create(edited_by=user, action='update',
                                                account_kdp=f"{obj_account.id}-{obj_account.username}",
                                                type='change_assign_user',
                                                value_new=f'{user_id}-{user_history.username}')

        send_noti_telegram(msg=f"Assign {_filter.qs.count()} Accounts To Users Successfully")

    except Exception as e:
        send_noti_telegram(msg=f"Assign Accounts To Users - Error: {e}")


def calculate_payments_by_status(payments_queryset, list_currency):
    payment_totals = {}
    payments = payments_queryset.values("status", "currency", "currency_rate").annotate(
        total=Sum("payout_amount")
    )

    # Initialize with 0
    payment_totals = {"Paid": 0, "Pending": 0, "Failed": 0, "Freeze": 0, "Resolved": 0}

    for item in payments:
        if item["status"] == "Paid":
            payment_totals["Paid"] += round(
                item["total"] / list_currency.get(item["currency_rate"]), 2
            )
        elif item["status"] == "Failed":
            payment_totals["Failed"] += round(
                item["total"] / list_currency.get(item["currency_rate"]), 2
            )
        elif item["status"] == "Pending":
            payment_totals["Pending"] += round(
                item["total"] / list_currency.get(item["currency_rate"]), 2
            )
        elif item["status"] == "Freeze":
            payment_totals["Freeze"] += round(
                item["total"] / list_currency.get(item["currency"]), 2
            )
        elif item["status"] == "Resolved":
            payment_totals["Resolved"] += round(
                item["total"] / list_currency.get(item["currency"]), 2
            )

    return payment_totals


@app.task(bind=True, name="resources_manage_accounts_export_csv_task", queue="hard")
def resources_manage_accounts_export_csv_task(self, request_user_id, data):  
    message = "None"  
    try:
        request_user = User.objects.get(id=request_user_id)
        send_csv_export_notification(msg=f"Upload '{request_user.username}|Resources|Manage Accounts|Export CSV' - START")
        

        if request_user.is_superuser:
            qs = KDPAccount.objects.order_by("-created_at").select_related(
                'browser', 
                'finance_bank__service'
            ).prefetch_related(
                'kdpsale_set',
                'kdppayment_set',
                'tags'
            ).all()
        else:
            data['user_by'] = request_user_id
            qs = KDPAccount.objects.order_by("-created_at").select_related(
                'browser', 
                'finance_bank__service'
            ).prefetch_related(
                'kdpsale_set',
                'kdppayment_set',
                'tags'
            ).filter(assigned_users=request_user)

        _filter = KDPManageAccountFilter(data=data, queryset=qs)

        column = [
            "ID",
            "USERNAME",
            "FIREBASE ID",
            "PROXY IP",
            "BANK NUMBER",
            "BANK ENDING",
            "BANK COUNTRY",
            "TAGS",
            "TEAM",
            "TOTAL PAYMENT PAID",
            "UNITS PAYMENT PAID",
            "TOTAL PAYMENT PENDING",
            "UNITS PAYMENT PENDING",
            "TOTAL PAYMENT FAILED",
            "UNITS PAYMENT FAILED",
            "ALL TIME SALES",
            "12 MONTH SALES",
            "ALL TIME UNITS SOLD",
            "12 MONTH UNITS SOLD",
            "ALL TIME PAID PAYMENTS",
            "12 MONTH PAID PAYMENTS",
            "ALL TIME PENDING PAYMENTS",
            "ALL TIME FAILED PAYMENTS",
            "ALL TIME FREEZE PAYMENTS",
            "ALL TIME RESOLVED PAYMENTS",
            "UNPAID ROYALTY",
            "UNPAID SALES",
            "UNPAID UNITS SOLD",
            "AMAZON ID",
            "FULLNAME",
            "STATUS",
            "SERVICE FINANCE",
            "PROVIDER FINANCE",
            "AGE (Months)",
            "COUNTRY",
            "STATE",
        ]

        request_username = request_user.username.split("@")[0]
        filename = f"{request_username}_resources_manage_accounts_export_csv_{datetime.datetime.now().timestamp()}.csv"

        twelve_months_ago = timezone.now().date() - relativedelta(months=12)

        with open(filename, "w", newline="") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=column)

            # Write the header row
            writer.writeheader()

            # Loop through the queryset and write each row to the CSV file
            for item in _filter.qs.iterator(chunk_size=100):
                try:
                    _tags = ",".join([obj_tag.name for obj_tag in item.tags.all()]) if item.tags else ""

                    service_finance = ''
                    provider_finance = ''
                    if item.finance_bank:
                        if item.finance_bank.service:
                            service_finance = item.finance_bank.service.email
                            provider_finance = item.finance_bank.service.provider
                    firebase_id = ''
                    proxy = ''
                    if item.browser:
                        firebase_id = item.browser.firebase_id
                        proxy = item.browser.proxy_ip

                    now = timezone.now()
                    age = relativedelta(now, item.created_at)
                    total_months = age.years * 12 + age.months

                    if total_months > 0:
                        age = f"{total_months} months"
                    else:
                        age = "Less than a month"

                    list_currency = get_currency_model(KDPPayment)
                    all_time_payments = calculate_payments_by_status(
                        item.kdppayment_set, list_currency
                    )
                    twelve_month_payments = calculate_payments_by_status(
                        item.kdppayment_set.filter(payment_date__gte=twelve_months_ago),
                        list_currency,
                    )

                    latest_payment_period = item.kdppayment_set.order_by('-sale_period_end').values('sale_period_end').first()

                    # Define unpaid_sales before using it
                    if latest_payment_period:
                        last_paid_date = latest_payment_period['sale_period_end']
                        unpaid_sales = item.kdpsale_set.filter(
                            ordered_at__gt=last_paid_date
                        ).values('currency', 'royalty')

                        unpaid_sales_count = unpaid_sales.count()
                        unpaid_units = unpaid_sales.aggregate(total=Sum('units_sold'))['total'] or 0
                    else:
                        # If no payments yet, all sales are unpaid
                        unpaid_sales = item.kdpsale_set.values('currency', 'royalty')
                        unpaid_sales_count = unpaid_sales.count()
                        unpaid_units = unpaid_sales.aggregate(total=Sum('units_sold'))['total'] or 0

                    unpaid_royalty = 0
                    list_currency = get_currency_model(KDPSale)

                    if unpaid_sales:
                        df = pd.DataFrame(unpaid_sales)
                        if not df.empty:
                            total = df.groupby('currency')['royalty'].sum().reset_index()
                            products_list = total.values.tolist()

                            for currency, amount in products_list:
                                rate = list_currency.get(currency, 1)  # default to 1 if currency not found
                                unpaid_royalty += amount / rate

                    row_dict = {
                        "ID": item.id,
                        "USERNAME": item.username,
                        "FIREBASE ID": firebase_id,
                        "PROXY IP": proxy,
                        "BANK NUMBER": f"'{item.bank_number}",
                        "BANK ENDING": f"'{item.bank_ending}",
                        "BANK COUNTRY": item.bank_country,
                        "TAGS": _tags,
                        "TEAM": item.team,
                        "TOTAL PAYMENT PAID": item.total_payment_paid,
                        "UNITS PAYMENT PAID": item.units_payment_paid,
                        "TOTAL PAYMENT PENDING": item.total_payment_pending,
                        "UNITS PAYMENT PENDING": item.units_payment_pending,
                        "TOTAL PAYMENT FAILED": item.total_payment_failed,
                        "UNITS PAYMENT FAILED": item.units_payment_failed,
                        "ALL TIME SALES": item.kdpsale_set.count(),
                        "12 MONTH SALES": item.kdpsale_set.filter(
                            ordered_at__gte=twelve_months_ago
                        ).count(),
                        "ALL TIME UNITS SOLD": item.kdpsale_set.aggregate(
                            total=Sum("units_sold")
                        )["total"]
                        or 0,
                        "12 MONTH UNITS SOLD": item.kdpsale_set.filter(
                            ordered_at__gte=twelve_months_ago
                        ).aggregate(total=Sum("units_sold"))["total"]
                        or 0,
                        "ALL TIME PAID PAYMENTS": round(all_time_payments["Paid"], 2),
                        "12 MONTH PAID PAYMENTS": round(
                            twelve_month_payments["Paid"], 2
                        ),
                        "ALL TIME PENDING PAYMENTS": round(
                            all_time_payments["Pending"], 2
                        ),
                        "ALL TIME FAILED PAYMENTS": round(
                            all_time_payments["Failed"], 2
                        ),
                        "ALL TIME FREEZE PAYMENTS": round(
                            all_time_payments["Freeze"], 2
                        ),
                        "ALL TIME RESOLVED PAYMENTS": round(
                            all_time_payments["Resolved"], 2
                        ),
                        "UNPAID ROYALTY": round(unpaid_royalty, 2),
                        "UNPAID SALES": unpaid_sales_count,
                        "UNPAID UNITS SOLD": unpaid_units,
                        "AMAZON ID": item.amazon_id,
                        "FULLNAME": item.full_name,
                        "STATUS": item.status,
                        "SERVICE FINANCE": service_finance,
                        "PROVIDER FINANCE": provider_finance,
                        "AGE (Months)": age,
                        "COUNTRY": item.country,
                        "STATE": item.state,
                    }
                    writer.writerow(row_dict)
                except:
                    pass

        path = upload_to_space(filename)

        send_csv_export_notification(msg=f"Upload '{request_user.username}|Resources|Manage Accounts|Export CSV' - COMPLETED")
        send_csv_export_notification(msg=f"Link Download: {path}")
        os.remove(filename)

    except Exception as e:
        send_csv_export_notification(msg=f"Upload '{request_user.username}|Resources|Manage Accounts|Export CSV' - ERROR: {e}")
        os.remove(filename)


@app.task(name="sync_units_sold", queue="hard")
def sync_units_sold():
    try:
        send_noti_telegram(msg=f"Sync Units Sold - START")

        accounts = KDPAccount.objects.all()

        # Iterate over each account
        for account in accounts:
            # Get all KDPSale related to the account
            sales = KDPSale.objects.filter(kdp_account=account)

            # Calculate the sum of units_sold for all_time
            all_time_units_sold = (
                sales.aggregate(total_units_sold=Sum("units_sold"))["total_units_sold"] or 0
            )

            # Calculate the sum of units_sold for the last 3 months
            three_months_ago = datetime.datetime.now() - datetime.timedelta(days=90)
            three_months_units_sold = (
                sales.filter(ordered_at__gte=three_months_ago).aggregate(
                    total_units_sold=Sum("units_sold")
                )["total_units_sold"]
                or 0
            )

            # Calculate the sum of units_sold for the last 6 months
            six_months_ago = datetime.datetime.now() - datetime.timedelta(days=180)
            six_months_units_sold = (
                sales.filter(ordered_at__gte=six_months_ago).aggregate(
                    total_units_sold=Sum("units_sold")
                )["total_units_sold"]
                or 0
            )

            # Calculate the sum of units_sold for the last 12 months
            twelve_months_ago = datetime.datetime.now() - datetime.timedelta(days=365)
            twelve_months_units_sold = (
                sales.filter(ordered_at__gte=twelve_months_ago).aggregate(
                    total_units_sold=Sum("units_sold")
                )["total_units_sold"]
                or 0
            )

            # Update the account with the calculated values
            account.total_units_sold_all_time = all_time_units_sold
            account.total_units_sold_3m = three_months_units_sold
            account.total_units_sold_6m = six_months_units_sold
            account.total_units_sold_12m = twelve_months_units_sold
            account.save()

        send_noti_telegram(msg=f"Sync Units Sold - COMPLETED")

    except Exception as e:
        send_noti_telegram(msg=f"Sync Units Sold - ERROR - {e}")


@app.task(name="sync_latest_download_sale_date", queue="hard")
def sync_latest_download_sale_date():
    try:
        send_noti_telegram(msg=f"Sync Latest Download Sale Date - START")
        accounts = KDPAccount.objects.order_by("id").all()
        
        for account in accounts:
            latest_download_sale = account.latest_download_sale
            if latest_download_sale:
                account.latest_download_sale_date = account.latest_download_sale.created_at
                account.save()
                
        send_noti_telegram(msg=f"Sync Latest Download Sale Date - COMPLETED")

    except Exception as e:
        send_noti_telegram(msg=f"Sync Latest Download Sale Date - ERROR - {e}")
