from django.conf import settings
from django.contrib.auth import get_user_model
from newmoon.celery import app
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from ..models import FService, ReceivingBank, TransactionUpload
from kdp.models import KDPAccount
from newmoon.utils import send_noti_telegram


@app.task(name="sync_finance_service_on_ggsheet", queue="hard")
def sync_finance_service_on_ggsheet():
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
    gc = gspread.authorize(creds)
    spreadsheet_id = "1YvGIUgRocT0KUEOA8xus86wyziZ9uVPWJBu__AmV5AA"
    wks = gc.open_by_key(spreadsheet_id)

    User = get_user_model()

    # Payooner
    worksheet = wks.worksheet('PO')
    records = worksheet.get_all_records()
    for item in records:
        print(item)
        email = item.get('email', None)
        print(email, 'payoneer')
        if not email:
            continue
        else:
            email = email.strip().lower()

        username = item.get("used_by", None)
        if username:
            username = username.strip().lower()
            obj_user = User.objects.filter(username=username).first()
        else:
            obj_user = None

        if FService.objects.filter(email=email, provider='payoneer').first():
            continue
        else:
            FService.objects.create(
                email=email,
                provider='payoneer',
                name=item.get('name', None),
                used_by=obj_user
            )
            print('CREATED!!!')
    # PingPong
    worksheet = wks.worksheet('PIPO')
    records = worksheet.get_all_records()
    for item in records:
        print(item)
        email = item.get('email', None)
        print(email, 'pingpong')
        if not email:
            continue
        else:
            email = email.strip().lower()

        username = item.get("used_by", None)
        if username:
            username = username.strip().lower()
            obj_user = User.objects.filter(username=username).first()
        else:
            obj_user = None

        if FService.objects.filter(email=email, provider='pingpong').first():
            continue
        else:
            FService.objects.create(
                email=email,
                provider='pingpong',
                name=item.get('name', None),
                used_by=obj_user
            )
            print('CREATED!!!')

    # Lian Lian
    worksheet = wks.worksheet('LL')
    records = worksheet.get_all_records()
    for item in records:
        print(item)
        email = item.get('email', None)
        print(email, 'pingpong')
        if not email:
            continue
        else:
            email = email.strip().lower()

        username = item.get("used_by", None)
        if username:
            username = username.strip().lower()
            obj_user = User.objects.filter(username=username).first()
        else:
            obj_user = None

        if FService.objects.filter(email=email, provider='lian_lian').first():
            continue
        else:
            FService.objects.create(
                email=email,
                provider='lian_lian',
                name=item.get('name', None),
                used_by=obj_user
            )
            print('CREATED!!!')

    send_noti_telegram(msg="Sync account Payoneer and PingPong and Lian Lian completed!")


@app.task(name="sync_receive_bank_on_ggsheet", queue="hard")
def sync_receive_bank_on_ggsheet():
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
    gc = gspread.authorize(creds)
    spreadsheet_id = "1YvGIUgRocT0KUEOA8xus86wyziZ9uVPWJBu__AmV5AA"
    wks = gc.open_by_key(spreadsheet_id)

    # Payooner
    for po_country in ["USD", "EUR", "SGD", "GBP", "CAD", "JPY"]:
        try:
            worksheet = wks.worksheet(f'PO-{po_country}')
        except:
            print(f"NOT EXIST SHEET {po_country}")
            continue
        records = worksheet.get_all_records()
        for item in records:
            print(item)
            currency = item.get("Currency", "").strip()
            bank_name = item.get("Bank name", "").strip()
            bank_address = item.get("Bank address", "").strip()
            routing = str(item.get("Routing (ABA)", "")).strip()
            bank_number = str(item.get("Account number", "")).strip()
            bank_type = str(item.get("Account type", "")).strip()
            beneficiary_name = item.get("Beneficiary name", "").strip()
            if bank_address:
                bank_country = bank_address.split(",")[-1].strip()
            else:
                bank_country = ""
            iban = str(item.get("IBAN", "")).strip()
            bic = str(item.get("BIC", "")).strip()
            email = item.get("email", "").strip()

            if po_country == "EUR":
                bank_number = iban

            if not email:
                send_noti_telegram(msg=f"[Sync Bank] Payoneer| Bank number| {bank_number} |{email} is not exists in System")
                continue

            email = email.lower()

            obj_service = FService.objects.filter(provider="payoneer", email=email).first()
            if not obj_service:
                send_noti_telegram(msg=f"[Sync Bank] Payoneer|{email} is not exists in System")
                continue

            obj_receive_bank = ReceivingBank.objects.filter(bank_number=bank_number).first()
            if obj_receive_bank and obj_receive_bank.service.email != email:
                send_noti_telegram(msg=f"[Sync Bank] Payoneer|{email}|Bank nubmer|{bank_number}  is exists in System")
                continue

            if not ReceivingBank.objects.filter(service=obj_service, bank_number=bank_number).first():
                ReceivingBank.objects.create(
                    service=obj_service,
                    currency=currency,
                    bank_name=bank_name,
                    bank_address=bank_address,
                    routing=routing,
                    bank_number=bank_number,
                    bank_type=bank_type,
                    beneficiary_name=beneficiary_name,
                    bank_country=bank_country,
                    iban=iban,
                    bic=bic
                )
    worksheet = wks.worksheet("PIPO-ALL")
    records = worksheet.get_all_records()
    for item in records:
        print(item)
        currency = item.get("Currency", "").strip()
        bank_name = item.get("Bank name", "").strip()
        bank_address = item.get("Bank address", "").strip()
        routing = str(item.get("Routing Number", "")).strip()
        bank_number = str(item.get("Bank Account number", "")).strip()
        bank_type = str(item.get("Account type", "")).strip()
        beneficiary_name = item.get("Beneficiary name", "").strip()
        bank_country = item.get("Bank Location", "").strip()
        iban = str(item.get("IBAN", "")).strip()
        bic = str(item.get("Swift Code/BIC", "")).strip()
        email = item.get("email", "").strip()

        if not email:
            send_noti_telegram(msg=f"[Sync Bank] Pingpong| Bank number| {bank_number} |{email} is not exists in System")
            continue

        email = email.lower()

        obj_service = FService.objects.filter(provider="pingpong", email=email).first()
        if not obj_service:
            send_noti_telegram(msg=f"[Sync Bank] Pingpong|{email} is not exists in System")
            continue

        obj_receive_bank = ReceivingBank.objects.filter(bank_number=bank_number).first()
        if obj_receive_bank and obj_receive_bank.service.email != email:
            send_noti_telegram(msg=f"[Sync Bank] Pingpong|{email}|Bank nubmer|{bank_number}  is exists in System")
            continue

        if not ReceivingBank.objects.filter(service=obj_service, bank_number=bank_number).first():
            ReceivingBank.objects.create(
                service=obj_service,
                currency=currency,
                bank_name=bank_name,
                bank_address=bank_address,
                routing=routing,
                bank_number=bank_number,
                bank_type=bank_type,
                beneficiary_name=beneficiary_name,
                bank_country=bank_country,
                iban=iban,
                bic=bic
            )

    # Lian Lian
    worksheet = wks.worksheet("LL-USD")
    records = worksheet.get_all_records()
    for item in records:
        currency = item.get("Currency", "").strip()
        bank_name = item.get("Bank Name", "").strip()
        bank_address = item.get("Bank Address", "").strip()
        routing = str(item.get("RoutingNumber", "")).strip()
        bank_number = str(item.get("Bank Account Number", "")).strip()
        # bank_type = str(item.get("Account type", "")).strip()
        beneficiary_name = item.get("Account Holders Name", "").strip()
        bank_country = item.get("Bank Country", "").strip()
        # iban = str(item.get("IBAN", "")).strip()
        bic = str(item.get("Swift Code", "")).strip()
        email = item.get("Email", "").strip()

        if not email:
            send_noti_telegram(msg=f"[Sync Bank] Lian Lian| Bank number| {bank_number} |{email} is not exists in System")
            continue

        email = email.lower()

        obj_service = FService.objects.filter(provider="lian_lian", email=email).first()
        if not obj_service:
            send_noti_telegram(msg=f"[Sync Bank] Lian Lian|{email} is not exists in System")
            continue

        if not ReceivingBank.objects.filter(service=obj_service, bank_number=bank_number).first():
            ReceivingBank.objects.create(
                service=obj_service,
                currency=currency,
                bank_name=bank_name,
                bank_address=bank_address,
                routing=routing,
                bank_number=bank_number,
                # bank_type=bank_type,
                beneficiary_name=beneficiary_name,
                bank_country=bank_country,
                # iban=iban,
                bic=bic
            )

    send_noti_telegram(msg="Sync Bank Payoneer and PingPong and Lian Lian completed!")
    print("FINISHED!!!!!")


@app.task(name="map_bank_with_kdp_account_on_ggsheet", queue="hard")
def map_bank_with_kdp_account_on_ggsheet():
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
    gc = gspread.authorize(creds)
    spreadsheet_id = "1XhjVOmFKGI6m2o49fq1jBs9UXLPGWqriGu49QOy2Olo"
    wks = gc.open_by_key(spreadsheet_id)

    User = get_user_model()

    # Payooner
    worksheet = wks.worksheet('IP1.20.04.2022')
    records = worksheet.get_all_records()
    for item in records:
        # print(item)
        username = item.get('username', None)
        bank_number = str(item.get('bank_number', None))
        if bank_number:
            obj_banks = ReceivingBank.objects.filter(bank_number=bank_number.strip())
        else:
            continue
        if obj_banks:
            if len(obj_banks) > 1:
                send_noti_telegram(msg=f"Map bank with kdp account on sheet Lieu: {bank_number} has multi bank number")
                continue
            else:
                obj_bank = obj_banks[0]
                if username:
                    obj_kdps = KDPAccount.objects.filter(username=username.strip())
                    if obj_kdps:
                        if len(obj_kdps) > 1:
                            send_noti_telegram(msg=f"Map bank with kdp account on sheet Lieu: {username} has multi accounts")
                            continue
                        else:
                            obj_kdp = obj_kdps[0]
                            obj_bank.kdp_accounts.add(obj_kdp)
                            obj_bank.total_kdp_account = len(obj_bank.kdp_accounts.all())
                            obj_bank.save()
                            if not obj_kdp.finance_bank:
                                obj_kdp.finance_bank = obj_bank
                                obj_kdp.save()

                            print(f"Map {username} to {bank_number}: Completed!")
                    else:
                        send_noti_telegram(msg=f"Map bank with kdp account on sheet Lieu: {username} not found in system eoffice")
                else:
                    continue
        else:
            send_noti_telegram(msg=f"Map bank with kdp account on sheet Lieu: {bank_number} not found in system eoffice")
        print(username, bank_number)

    send_noti_telegram(msg="Map bank with kdp account on sheet Lieu: Completed!")
    print("FINISHED!!!!!")
