import random
from browser.models import FingerBrowser
import gspread
from django.conf import settings
from django.contrib.auth import get_user_model
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime

from kdp.models import KDPAccount, KDPAccountHistory, KDPTeam
from newmoon.celery import app
from resources.filters import ProxyServiceFilter
from resources.models import InfoService, Supplier, MailService, ProxyService
from resources.tasks.proxy_service import resync_proxy_account_count


User = get_user_model()

@app.task(bind=True, name="import_info", queue="hard")
def import_info(self, sheets_id, sheet_name):
    info_exists = ''
    info_success = 0
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
    gc = gspread.authorize(creds)
    spreadsheet_id = sheets_id
    wks = gc.open_by_key(spreadsheet_id)
    worksheet = wks.worksheet(sheet_name)
    records = worksheet.get_all_records()
    for item in records:
        name = item.get('Full Name', None)
        city = item.get('City', None)
        address = item.get('Address', None)
        state = item.get('State', None)
        zipcode = item.get('Zip', None)
        ssn = item.get('SSN', None)
        phone = item.get('Phone', None)
        dob = item.get('DOB', None)
        note = item.get('Note', None)
        supplier = item.get('Supplier', None)
        # check exists
        obj_exist = InfoService.objects.filter(ssn=ssn).first()
        if not obj_exist:
            if dob:
                dob = datetime.strptime(dob, '%b %d, %Y')
            else:
                dob = ''
            obj_created = InfoService.objects.create(name=str(name).strip(),
                                                     city=str(city).strip(),
                                                     address=str(address).strip(),
                                                     state=str(state).strip(),
                                                     zipcode=zipcode if str(zipcode).strip() else '',
                                                     ssn=str(ssn).strip(),
                                                     phone=phone if str(phone).strip().strip("'") else '',
                                                     dob=dob,
                                                     note=note if str(note).strip() else ''
                                                     )
            info_success += 1
            if supplier:
                obj_supplier = Supplier.objects.filter(name=supplier.strip()).first()
                obj_created.supplier = obj_supplier
                obj_created.save()
        else:
            info_exists += f'{ssn},'

    return f"{info_success},{info_exists}"


@app.task(bind=True, name="import_supplier", queue="hard")
def import_supplier(self, sheets_id, sheet_name):
    supplier_exists = ''
    supplier_success = 0
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
    gc = gspread.authorize(creds)
    spreadsheet_id = sheets_id
    wks = gc.open_by_key(spreadsheet_id)
    worksheet = wks.worksheet(sheet_name)
    records = worksheet.get_all_records()
    for item in records:
        name = item.get('Name', None)
        address = item.get('Address', None)
        phone = item.get('Phone', None)
        note = item.get('Note', None)

        # check exists
        obj_exist = Supplier.objects.filter(name=name).first()
        if not obj_exist:
            obj_created = Supplier.objects.create(name=str(name).strip(),
                                                  address=address if str(address).strip() else '',
                                                  phone=phone if str(phone).strip().strip("'") else '',
                                                  note=note if str(note).strip() else ''
                                                  )
            supplier_success += 1
        else:
            supplier_exists += f"{name},"

    return f"{supplier_success},{supplier_exists}"


@app.task(bind=True, name="import_mail", queue="hard")
def import_mail(self, sheets_id, sheet_name):
    mail_exists = ''
    mail_success = 0
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
    gc = gspread.authorize(creds)
    spreadsheet_id = sheets_id
    wks = gc.open_by_key(spreadsheet_id)
    worksheet = wks.worksheet(sheet_name)
    records = worksheet.get_all_records()
    for item in records:
        username = item.get('Username', None)
        password = item.get('Password', None)
        mail_2fa = item.get('2FA', None)
        note = item.get('Note', None)
        supplier = item.get('Supplier', None)
        mail_type = item.get('Type', None)
        recovery = item.get('Recovery', None)
        team_name = item.get('Team', None)
        try:
            obj_team = KDPTeam.objects.filter(name=team_name).first()
            # check exists
            obj_exist = MailService.objects.filter(username=username).first()
            if not obj_exist:
                obj_created = MailService.objects.create(username=str(username).strip(),
                                                         password=str(password).strip(),
                                                         mail_2fa=mail_2fa if str(mail_2fa).strip().strip("'") else '',
                                                         note=note if str(note).strip() else '',
                                                         type=mail_type if str(mail_type).strip() else '',
                                                         recovery=recovery if str(recovery).strip() else '',
                                                         )
                if obj_team:
                    obj_created.team = obj_team
                mail_success += 1
                if supplier:
                    obj_supplier = Supplier.objects.filter(name=supplier.strip()).first()
                    obj_created.supplier = obj_supplier
                obj_created.save()
            else:
                obj_exist.objects.password = str(password).strip()
                obj_exist.mail_2fa = mail_2fa if str(mail_2fa).strip().strip("'") else ''
                obj_exist.note = note if str(note).strip() else ''
                obj_exist.type = mail_type if str(mail_type).strip() else ''
                obj_exist.recovery = recovery if str(recovery).strip() else '',
                if obj_team:
                    obj_created.team = obj_team
                mail_success += 1
                if supplier:
                    obj_supplier = Supplier.objects.filter(name=supplier.strip()).first()
                    obj_created.supplier = obj_supplier
                obj_exist.save()
                mail_exists += f"{username},"
        except Exception as e:
            mail_exists += f"{username} - {e},"
    return f"{mail_success},{mail_exists}"


@app.task(bind=True, name="import_proxy", queue="hard")
def import_proxy(self, sheet_id, sheet_name):
    proxy_exists = ''
    proxy_success = 0
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
    gc = gspread.authorize(creds)
    wks = gc.open_by_key(sheet_id)
    worksheet = wks.worksheet(sheet_name)
    records = worksheet.get_all_records()
    for item in records:
        ip = item.get('IP', None)
        port = item.get('Port', None)
        username = item.get('Username', None)
        password = item.get('Password', None)
        city = item.get("City", None)
        region = item.get("Region", None)
        country = item.get('Country', None)
        note = item.get('Note', None)
        type = item.get('Type', None)
        supplier = str(item.get('Supplier', None))

        # check exists
        obj_exist = ProxyService.objects.filter(ip=ip, port=port).first()
        if not obj_exist:
            obj_created = ProxyService.objects.create(
                ip=str(ip).strip(),
                port=str(port).strip(),
                username=str(username).strip(),
                password=str(password).strip(),
                city=city if str(city).strip() else "",
                region=region if str(region).strip() else "",
                country=country if str(country).strip() else "",
                type=type if str(type).strip() else "HTTP",
                note=note if str(note).strip() else "",
            )
            proxy_success += 1
            if supplier:
                obj_supplier = Supplier.objects.filter(name=supplier.strip()).first()
                obj_created.supplier = obj_supplier
                obj_created.save()
        else:
            proxy_exists += f"{ip},"
    return f"{proxy_success},{proxy_exists}"


@app.task(bind=True, name="replace_proxy", queue="hard")
def replace_proxy(self, request_user_id, data):
    sheet_id = data["sheet_id"]
    sheet_name = data["sheet_name"]
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = ServiceAccountCredentials.from_json_keyfile_dict(
        settings.GGSHEET_JSON_CONFIG, scope
    )
    gc = gspread.authorize(creds)
    wks = gc.open_by_key(sheet_id)
    worksheet = wks.worksheet(sheet_name)
    records = worksheet.get_all_records()
    request_user = User.objects.get(id=request_user_id)

    sheet_proxies = [
        {
            "ip": record.get("IP", None),
            "port": record.get("Port", None),
            "username": record.get("Username", None),
            "password": record.get("Password", None),
        }
        for record in records
    ]

    new_proxies = ProxyService.objects.filter(
        ip__in=[proxy["ip"] for proxy in sheet_proxies],
        port__in=[proxy["port"] for proxy in sheet_proxies],
    )
    new_proxies_count = new_proxies.count()

    # Convert the comma-separated string of old proxy IPs to a list
    old_proxy_ips = data["old_proxies"].split(",")
    old_proxy_ips = [ip.strip() for ip in old_proxy_ips if ip.strip()]

    if len(old_proxy_ips) == 0 or new_proxies_count == 0:
        return f"0,{new_proxies_count}"

    finger_browsers = FingerBrowser.objects.filter(proxy_ip__in=old_proxy_ips)

    request_user = User.objects.get(id=request_user_id)
    total_updated_accounts = 0

    # Convert new_proxies queryset to a list for easier manipulation
    available_proxies = list(new_proxies)

    for browser in finger_browsers:
        if not available_proxies:
            # If we run out of proxies, we can either break or start over
            # Here, we'll start over by resetting the list
            available_proxies = list(new_proxies)

        # Select a random proxy from the available ones
        new_proxy = random.choice(available_proxies)

        old_proxy_ip = browser.proxy_ip
        old_proxy_port = browser.proxy_port

        # Update the browser with the new proxy information
        browser.proxy_ip = new_proxy.ip
        browser.proxy_port = new_proxy.port
        browser.proxy_user = new_proxy.username
        browser.proxy_pass = new_proxy.password
        browser.save()

        # Remove the used proxy from the available list
        available_proxies.remove(new_proxy)

        # Update associated KDPAccounts
        associated_accounts = KDPAccount.objects.filter(browser=browser)
        for account in associated_accounts:
            account.browser = browser
            account.save()
            KDPAccountHistory.objects.create(
                edited_by=request_user,
                action="update",
                account_kdp=f"{account.id}-{account.username}",
                type="change_proxy",
                value_old=f"{old_proxy_ip}:{old_proxy_port}",
                value_new=f"{new_proxy.ip}:{new_proxy.port}",
            )
            total_updated_accounts += 1

    resync_proxy_account_count.delay()

    return f"{total_updated_accounts},{new_proxies_count}"
