import csv
import random
import time
import uuid

import firebase_admin
import gspread
from django.conf import settings
from django.contrib.auth import get_user_model
from firebase_admin import firestore
from google.auth.exceptions import TransportError
from googleapiclient.errors import HttpError
from newmoon.celery import app
from oauth2client.service_account import ServiceAccountCredentials
from slugify import slugify

from browser.models import FingerBrowser, BrowserTag
from .utils.fake_browser import create_fake_finger

User = get_user_model()


@app.task(bind=True, name="sync_user", queue="hard")
def sync_user(self, sync_users):
    browsers_accounts = sync_users.split(',')

    # Connect firebase
    try:
        from .firebase_account import acc_dana_browser
        authen = firebase_admin.credentials.Certificate(acc_dana_browser)
        default_app = firebase_admin.initialize_app(authen)
    except:
        pass
    #

    for user_firebase in browsers_accounts:

        # Get data firebase
        browsers = firestore.client().collection(u'users').document(user_firebase).collection(u'browsers').get()

        # Handle FingerBrowser
        for browser in browsers:
            browser_id = browser.id
            firebase = browser.to_dict()
            try:
                created = User.objects.get_or_create(username=user_firebase, defaults={'username': user_firebase,
                                                                                       'password': 'newmoon@123',
                                                                                       'email': user_firebase
                                                                                       })

                user = User.objects.filter(username=user_firebase).first()
            except:
                print(f"User {user_firebase} error create")
                continue

            if firebase['typeProxy']:
                proxy_type = firebase['typeProxy'].strip()
            else:
                proxy_type = "HTTP"
            proxy_ip = firebase['ipProxy'].strip() if firebase['ipProxy'] else None
            proxy_port = firebase['portProxy'].strip() if firebase['portProxy'] else None
            proxy_user = firebase['userProxy'].strip() if firebase['userProxy'] else None
            proxy_pass = firebase['passProxy'].strip() if firebase['passProxy'] else None
            try:
                if not FingerBrowser.objects.filter(user=user, firebase_id=browser_id).exists():
                    finger = FingerBrowser.objects.create(user=user,
                                                          firebase_id=browser_id,
                                                          proxy_type=proxy_type,
                                                          proxy_ip=proxy_ip,
                                                          proxy_port=proxy_port,
                                                          proxy_user=proxy_user,
                                                          proxy_pass=proxy_pass,
                                                          profile_name=firebase['profileName'].strip(),
                                                          browser_type=firebase['type'].strip(),
                                                          finger_info=firebase['dataFake'],
                                                          webgl=firebase['dataFake']['DanaFP.webgl.GPU'],
                                                          )
                else:
                    finger = FingerBrowser.objects.filter(user=user, firebase_id=browser_id).first()
                    finger.proxy_type = proxy_type
                    finger.proxy_ip = proxy_ip
                    finger.proxy_port = proxy_port
                    finger.proxy_user = proxy_user
                    finger.proxy_pass = proxy_pass
                    finger.profile_name = firebase['profileName'].strip()
                    finger.browser_type = firebase['type'].strip()
                    finger.finger_info = firebase['dataFake']
                    finger.webgl = firebase['dataFake']['DanaFP.webgl.GPU']
                    finger.save()
            except:
                continue

            # Handle assign user
            from .firebase_account import assign_users

            for email, assigns in assign_users.items():
                try:
                    user_assign = email.lower()
                    created = User.objects.get_or_create(username=user_assign, defaults={'username': user_assign,
                                                                                         'password': 'newmoon@123',
                                                                                         'email': user_assign})
                    obj_user = User.objects.filter(username=user_assign).first()
                except:
                    print(f"User {user_assign} don't exists")
                    continue

                if assigns:
                    for username_assign_user in assigns:
                        if username_assign_user == user_firebase:
                            try:
                                obj_assign_user = User.objects.filter(username=username_assign_user).first()
                            except:
                                print(f"User assign {username_assign_user} don't exists")
                                continue
                            if obj_assign_user:
                                finger.assigned_users.add(obj_user)
                                finger.save()
                            break
    return "done"


@app.task(bind=True, name="sync_all_user", queue="hard")
def sync_all_user(self):
    try:
        from .firebase_account import acc_dana_browser
        authen = firebase_admin.credentials.Certificate(acc_dana_browser)
        default_app = firebase_admin.initialize_app(authen)
    except:
        pass

    # Get all user
    from .firebase_account import assign_users_test, assign_users
    for email, assigns in assign_users.items():
        try:
            user_assign = email.lower()
            obj_user = User.objects.filter(username=user_assign).first()
        except:
            continue

        if assigns:
            for email_assign_user in assigns:

                # Get data firebase
                user_firebase = email_assign_user
                browsers = firestore.client().collection(u'users').document(user_firebase).collection(
                    u'browsers').get()

                # Handle FingerBrowser
                for browser in browsers:
                    browser_id = browser.id
                    firebase = browser.to_dict()
                    try:
                        user = User.objects.get(username__exact=user_firebase)
                        # print("===================")
                        # print(user)
                    except:
                        continue

                    if firebase['typeProxy']:
                        proxy_type = firebase['typeProxy'].strip()
                    else:
                        proxy_type = "HTTP"
                    proxy_ip = firebase['ipProxy'].strip() if firebase['ipProxy'] else None
                    proxy_port = firebase['portProxy'].strip() if firebase['portProxy'] else None
                    proxy_user = firebase['userProxy'].strip() if firebase['userProxy'] else None
                    proxy_pass = firebase['passProxy'].strip() if firebase['passProxy'] else None
                    try:
                        if not FingerBrowser.objects.filter(user=user, firebase_id=browser_id).exists():
                            finger = FingerBrowser.objects.create(user=user,
                                                                  firebase_id=browser_id,
                                                                  proxy_type=proxy_type,
                                                                  proxy_ip=proxy_ip,
                                                                  proxy_port=proxy_port,
                                                                  proxy_user=proxy_user,
                                                                  proxy_pass=proxy_pass,
                                                                  profile_name=firebase['profileName'].strip(),
                                                                  browser_type=firebase['type'].strip(),
                                                                  finger_info=firebase['dataFake'],
                                                                  webgl=firebase['dataFake']['DanaFP.webgl.GPU'],
                                                                  )
                        else:
                            finger = FingerBrowser.objects.filter(user=user, firebase_id=browser_id).first()
                            finger.proxy_type = proxy_type
                            finger.proxy_ip = proxy_ip
                            finger.proxy_port = proxy_port
                            finger.proxy_user = proxy_user
                            finger.proxy_pass = proxy_pass
                            finger.profile_name = firebase['profileName'].strip()
                            finger.browser_type = firebase['type'].strip()
                            finger.finger_info = firebase['dataFake']
                            finger.webgl = firebase['dataFake']['DanaFP.webgl.GPU']
                            finger.save()
                    except:
                        print("Error finger update or create")
                        continue
                # Handle assign user
                if email_assign_user:
                    try:
                        obj_assign_user = User.objects.filter(username=email_assign_user).first()
                    except:
                        print("user assign don't exists")
                        continue
                    if obj_assign_user:
                        finger.assigned_users.add(obj_user)
                        finger.save()

    return "done"


@app.task(bind=True, name="import_finger_csv", queue="hard")
def import_finger_csv(self, file_data, username):
    data_csv = csv.DictReader(file_data.splitlines())
    _count_success = 0
    _count_fail = 0
    _names_fail = ''
    user = User.objects.get(username__exact=username)
    # Handle import
    for column in data_csv:
        if column['profile_name'].strip():
            try:
                finger_info = create_fake_finger()
                firebase_id = str(uuid.uuid4().hex)
                _proxy_type = column['proxy_type']
                if _proxy_type:
                    _proxy_type = _proxy_type.lower()
                    if _proxy_type == 'http' or _proxy_type == 'https':
                        _proxy_type = _proxy_type.upper()
                    if _proxy_type == 'socks4' or _proxy_type == 'socks5':
                        _proxy_type = _proxy_type.capitalize()
                else:
                    _proxy_type = 'HTTP'
                obj_finger = FingerBrowser.objects.create(
                    user=user,
                    firebase_id=firebase_id,
                    proxy_type=_proxy_type,
                    proxy_ip=column['proxy_ip'].strip(),
                    proxy_port=column['proxy_port'].strip(),
                    proxy_user=column['proxy_user'].strip(),
                    proxy_pass=column['proxy_pass'].strip(),
                    profile_name=column['profile_name'].strip(),
                    browser_type=column['browser_type'].strip(),
                    finger_info=finger_info,
                    webgl=finger_info.get("DanaFP.webgl.GPU"),
                    note=column['note'].strip(),
                )
                obj_finger.assigned_users.add(user)
            except:
                _count_fail += 1
                _names_fail += column['profile_name'] + ','
                continue

            tags = column['tags'].split(",")
            for tag in tags:
                slug = slugify(tag)
                if BrowserTag.objects.filter(slug=slug).exists():
                    obj_tag = BrowserTag.objects.get(slug=slug)
                else:
                    obj_tag = BrowserTag.objects.create(name=tag, slug=slug)
                obj_finger.tags.add(obj_tag)
            _count_success += 1
    return f"{_count_success},{_count_fail},{_names_fail}"


@app.task(bind=True, name="update_finger_ggsheet", queue="hard")
def update_finger_ggsheet(self, sheets_id, sheet_name):
    _count_success = 0
    _count_fail = 0
    _names_fail = ''
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
    gc = gspread.authorize(creds)
    spreadsheet_id = sheets_id
    wks = gc.open_by_key(spreadsheet_id)

    def get_worksheet_data(attempts=5):
        for n in range(attempts):
            try:
                worksheet = wks.worksheet(sheet_name)
                return worksheet.get_all_records()
            except (HttpError, TransportError) as error:
                if n == attempts - 1:
                    raise
                time.sleep((2**n) + random.random())  # Exponential backoff

    try:
        records = get_worksheet_data()
    except Exception as e:
        return f"Failed to fetch data: {str(e)}"

    for item in records:
        firebase_id = item.get('firebase_id', None)
        profile_name = item.get('profile_name', None)
        proxy_ip = item.get('proxy_ip', None)
        proxy_port = item.get('proxy_port', None)
        proxy_user = item.get('proxy_user', None)
        proxy_pass = item.get('proxy_pass', None)
        note = item.get('note', None)
        proxy_type = item.get('proxy_type', None)
        try:
            obj_finger = FingerBrowser.objects.filter(firebase_id=firebase_id).first()
            if obj_finger:
                check_update = False
                if profile_name:
                    obj_finger.profile_name = profile_name
                    check_update = True
                if proxy_type:
                    obj_finger.proxy_type = proxy_type
                    check_update = True
                if proxy_ip:
                    obj_finger.proxy_ip = proxy_ip
                    check_update = True
                if proxy_port:
                    obj_finger.proxy_port = proxy_port
                    check_update = True
                if proxy_user:
                    obj_finger.proxy_user = proxy_user
                    check_update = True
                if proxy_pass:
                    obj_finger.proxy_pass = proxy_pass
                    check_update = True
                if note:
                    obj_finger.note = note
                    check_update = True
                if check_update:
                    obj_finger.save()
                    _count_success += 1
        except:
            _count_fail += 1
            _names_fail += firebase_id + ','
            continue
    return f"{_count_success},{_count_fail},{_names_fail}"
