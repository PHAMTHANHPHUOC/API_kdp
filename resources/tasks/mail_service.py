import csv
from datetime import datetime
import os
import requests
from newmoon.s3 import upload_to_space
from pymongo import MongoClient

from django.contrib.auth import get_user_model
from django.db.models import Q

from kdp.models import KDPAccount, KDPTeam
from newmoon.celery import app
from newmoon.utils import send_csv_export_notification, send_noti_telegram
from resources.filters import MailServiceFilter, MailServicePublisherFilter
from resources.models import MailService
import gspread
from django.conf import settings
from oauth2client.service_account import ServiceAccountCredentials


User = get_user_model()

@app.task(name="scan_mail_account", queue="hard")
def scan_mail_account():
    list_obj_mail = MailService.objects.all()
    try:
        for obj_mail in list_obj_mail:
            check_mail_account = KDPAccount.objects.filter(username=obj_mail.username).first()
            if check_mail_account:
                obj_mail.kdp_account = check_mail_account
                obj_mail.save()
    except Exception as e:
        send_noti_telegram(msg=f" Resource - Scan Mail Account - Failed - {e}")
    send_noti_telegram(msg=f" Resource - Scan Mail Account - COMPLETED")


@app.task(name="check_gmail_live_die", queue="hard")
def check_gmail_live_die():
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
    gc = gspread.authorize(creds)
    spreadsheet_id = '1Evc8EAagdCwowaJFSbq8TIV-qlzK_NlJcx7QIpqF6rY'
    wks = gc.open_by_key(spreadsheet_id)
    sheet_name = 'scan_gmail_live_die'
    worksheet = wks.worksheet(sheet_name)
    records = worksheet.get_all_records()

    # Config header
    url = "https://peoplestack-pa.clients6.google.com/$rpc/peoplestack.PeopleStackAutocompleteService/Lookup"

    headers = {
        # "authorization": "SAPISIDHASH 1651653091_237995012edfcf0fc73ddbe1e5d0b47ff664c286",
        "content-type": "application/json+protobuf",
        # "cookie": "1P_JAR=2022-05-04-08; SID=Jwjl0O_W3lGmQRFRU4saBNhF67HAGiKUs30TOab53erQHmWgpXoVaQHNUQKYYCONfEAkMg.; __Secure-1PSID=Jwjl0O_W3lGmQRFRU4saBNhF67HAGiKUs30TOab53erQHmWgH8xglEAo311x0a4RmLiDJA.; __Secure-3PSID=Jwjl0O_W3lGmQRFRU4saBNhF67HAGiKUs30TOab53erQHmWgRiwH6990qdgqGiQqnPY5Jg.; HSID=AhGuCVw9sMoBQJ-B2; SSID=AtYHFmbUbWYci7H65; APISID=OdzpiSejubEDYXW_/AXF_gQBF8-chtrmT4; SAPISID=lYzGixkqQjd9y7jm/AEmKxqB9U7Y-C7pZx; __Secure-1PAPISID=lYzGixkqQjd9y7jm/AEmKxqB9U7Y-C7pZx; __Secure-3PAPISID=lYzGixkqQjd9y7jm/AEmKxqB9U7Y-C7pZx; SEARCH_SAMESITE=CgQIrJUB; OGPC=19022519-1:; OGP=-19022519:; AEC=AakniGOde6yW4ae7mGLzJQg-4axrga_qOe8kcy7R-Vx3SsgBbXQCm8JqhL0; NID=511=ANN7J-R8tkSYgx8rPE2QihO7LVC7KaRhXHiB6p6GNcTiX3qK38Ifn4FiDGBW1qM4bdr2txGq7LPfFCPyocnjRwMiqLvm0OXoFqbSE95L1lpTrES7hAkhv663FXpTVpXgbXZxJBrGK082Q3fdVv6-_SI0cHZE44qJxzTXKJWQO4zQRy6xYn28-pJ95et_HRrVvko25Ke4x-uenOfIJQHA0PW0TzELb4D1F2y4VPxkfg; SIDCC=AJi4QfGd3SiEY6Vjf660CuaBxznwtWEusniEZaMUzxvbegzuP6-WEMluqfE7546BUVP2gaLO2wc; __Secure-3PSIDCC=AJi4QfGgVqV13w0auhd-hKwbHHehr-5ms5CAnSjZWdMoFpftnRKBJd46FJgtDZL5x_XEyCGnTQ",
        "origin": "https://drive.google.com",
        "pragma": "no-cache",
        "referer": "https://drive.google.com/",
        # "x-goog-api-key": "AIzaSyC4JjdyoZPBZbhiXypJRsdhGicms9lgzoA",
        "x-goog-authuser": "0",
        "x-user-agent": "grpc-web-javascript/0.1"
    }

    for item in records:
        auth = item.get('authorization', None)
        cookie = item.get('cookie', None)
        x_google_api_key = item.get('x-goog-api-key', None)
        headers['authorization'] = auth
        headers['cookie'] = cookie
        headers['x-goog-api-key'] = x_google_api_key
        list_obj_mail = MailService.objects.all()
        for obj_mail in list_obj_mail:
            payload = f'[58,[1],[["{obj_mail.username}"]]]'
            r = requests.post(url=url, headers=headers, data=payload)
            try:
                r.raise_for_status()
                if "https://lh3.googleusercontent.com" in r.content.decode('utf-8'):
                    if obj_mail.status == "die" or obj_mail.status == "verify":
                        obj_mail.status = 'live'
                        obj_mail.save()
                    # print(obj_mail.username, "is LIVE")
                else:
                    obj_mail.status = 'die'
                    obj_mail.save()
                    # print(obj_mail.username, "is DIE")
            except Exception as e:
                print(" Cookie is expired!")
                print(e)
                send_noti_telegram(msg=f" Resource - Check Status Mail  - Cookie is expired!")
                return 'done'
    send_noti_telegram(msg=f" Resource - Check Status Mail  - Completed")


@app.task(name="sync_mail_service", queue="hard")
def sync_mail_service():
    send_noti_telegram(msg=f"Sync Mail Service - START")
    try:
        MONGO_URI = "mongodb://dev:Newmoon%402024@192.168.249.124:27017/?authMechanism=SCRAM-SHA-1"
        client = MongoClient(MONGO_URI)
        db = client['newmoon_inbox']
        email_col = db['email']

        # Fetch all documents from the 'emails' collection
        all_emails = email_col.find({})
        count = 1

        # Iterate through all documents and print the username
        for email in all_emails:

            username = email['username']
            mail_service = MailService.objects.filter(username=username)
            if mail_service.exists():
                mail_service = mail_service.first()

                kdp_account = KDPAccount.objects.filter(username=username)
                if kdp_account.exists():
                    mail_service.kdp_account = kdp_account.first()

                mail_service.username = email['username']
                mail_service.password = email['password']
                mail_service.mail_2fa = email['two_factor_authentication']
                mail_service.type = email['type']
                mail_service.recovery = email['recovery_email']

                mail_service.save()
            else:
                kdp_account = KDPAccount.objects.all().filter(username=username)

                MailService.objects.create(
                    username=email['username'],
                    password=email['password'],
                    mail_2fa=email['two_factor_authentication'],
                    type=email['type'],
                    recovery=email['recovery_email'],
                    kdp_account=kdp_account.first() if kdp_account.exists() else None
                )

            count += 1

        # Close the connection
        client.close()
        send_noti_telegram(msg=f"Sync Mail Service - COMPLETED")

    except Exception as e:
        send_noti_telegram(msg=f"Sync Mail Service - Failed - {e}")


@app.task(bind=True, name="resources_mails_export_csv_task", queue="hard")
def resources_mails_export_csv_task(self, request_user_id, data):
    try:
        request_user = User.objects.get(id=request_user_id)
        send_csv_export_notification(
            msg=f"Upload '{request_user.username}|Resources|Mails|Export CSV' - START"
        )

        if request_user.is_superuser:
            qs = (
                MailService.objects.order_by("-created_at")
                .select_related("kdp_account")
                .all()
            )
            _filter = MailServiceFilter(data=data, queryset=qs)
        else:
            data["user_by"] = request_user.id
            user_team = KDPTeam.objects.filter(
                Q(leader=request_user) | Q(assigned_users=request_user)
            ).first()
            qs = (
                MailService.objects.filter(kdp_account__team=user_team)
                .select_related("kdp_account", "kdp_account__team")
                .order_by("-created_at")
            )
            _filter = MailServicePublisherFilter(
                data=data, queryset=qs
            )

        request_username = request_user.username.split("@")[0]
        filename = f"{request_username}_resources_mails_export_csv_{datetime.now().timestamp()}.csv"

        column = [
            "EMAIL",
            "PASSWORD",
            "RECOVERY",
            "2FA",
            "TYPE",
            "KDP ACCOUNT",
            "STATUS",
            "TUS ALL TIME",
            "TUS 3 MONTHS",
            "TUS 6 MONTHS",
            "TUS 12 MONTHS",
        ]

        with open(filename, "w", newline="") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=column)

            # Write the header row
            writer.writeheader()

            # Loop through the queryset and write each row to the CSV file
            for obj in _filter.qs.iterator(chunk_size=100):
                kdp_account = obj.kdp_account.username if obj.kdp_account else "-"
                tus_all_time = (
                    obj.kdp_account.total_units_sold_all_time
                    if obj.kdp_account
                    else "-"
                )
                tus_3m = obj.kdp_account.total_units_sold_3m if obj.kdp_account else "-"
                tus_6m = obj.kdp_account.total_units_sold_6m if obj.kdp_account else "-"
                tus_12m = (
                    obj.kdp_account.total_units_sold_12m if obj.kdp_account else "-"
                )

                row_dict = {
                    "EMAIL": obj.username,
                    "PASSWORD": obj.password,
                    "RECOVERY": obj.recovery,
                    "2FA": obj.mail_2fa,
                    "TYPE": obj.type,
                    "KDP ACCOUNT": kdp_account,
                    "STATUS": obj.status,
                    "TUS ALL TIME": tus_all_time,
                    "TUS 3 MONTHS": tus_3m,
                    "TUS 6 MONTHS": tus_6m,
                    "TUS 12 MONTHS": tus_12m,
                }
                writer.writerow(row_dict)

        path = upload_to_space(filename)

        send_csv_export_notification(
            msg=f"Upload '{request_user.username}|Resources|Mail|Export CSV' - COMPLETED"
        )
        send_csv_export_notification(msg=f"Link Download: {path}")
        os.remove(filename)

    except Exception as e:
        send_csv_export_notification(
            msg=f"Upload '{request_user.username}|Resources|Mail|Export CSV' - ERROR: {e}"
        )
        os.remove(filename)
