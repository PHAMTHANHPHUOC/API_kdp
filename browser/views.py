import logging
import time

import uuid
import csv

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseRedirect, HttpResponse
from django.shortcuts import render
from django.urls import reverse

from newmoon.decorators import superuser_required
from newmoon.utils import send_noti_telegram
from .tables import FingerBrowserTable
from .filters import FingerBrowserFilter
from .models import FingerBrowser, BrowserTag
from kdp.models import KDPAccountHistory, KDPAccount
from django.db.models import Q, F, Count
from django_tables2 import RequestConfig
from .form import FingerForm
from slugify import slugify
from .utils.fake_browser import create_fake_finger
from django.shortcuts import redirect
from django.http import JsonResponse
from django.contrib.auth import get_user_model
import firebase_admin
from firebase_admin import firestore
from .tasks import sync_user, sync_all_user, import_finger_csv, update_finger_ggsheet
from celery.result import AsyncResult

from .csv.browser import csv_export_browser_with_filter

User = get_user_model()


@login_required
def list_finger_browser(request):
    data = request.GET.copy()

    if request.user.is_superuser:
        qs = FingerBrowser.objects.order_by("-created_at").all()
    else:
        data['user_by'] = request.user.id
        qs = FingerBrowser.objects.order_by("-created_at").filter(assigned_users=request.user)

    _filter = FingerBrowserFilter(request=request, data=data, queryset=qs)
    table = FingerBrowserTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)

    # Get all tags Name
    tags = BrowserTag.objects.all().values('name')

    return render(
        request,
        'browser/fingers.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
            'option_tags': list(tags),

        },
    )


#  Create Finger Browser
@login_required
def create_finger_browser(request):
    # Get all tags Name
    tags = BrowserTag.objects.all().values('name')

    return render(request, "browser/create_fingers.html",
                  {
                      'option_tags': list(tags),
                  },
                  )


# import by csv
@login_required
def import_browser_by_csv(request):
    data = {}
    if "GET" == request.method:
        return render(request, "browser/import_browser_by_csv.html", data)
    else:
        csv_file = request.FILES["csv_file"]
        if not csv_file.name.endswith('.csv'):
            messages.error(request, 'File is not CSV type')
            return HttpResponseRedirect(reverse("browser:import_browser_by_csv"))

        file_data = csv_file.read().decode("utf-8")
        username = request.user.username
        process_import = import_finger_csv.delay(file_data, username)
        print(f"{process_import.id}")
        task_id = process_import.id
        return render(request, "browser/import_browser_by_csv.html", context={"task_id": task_id})


@login_required
def import_finger_status(request):
    data = request.GET.copy()
    task_id = data['task_id']
    res = AsyncResult(str(task_id))
    # print(res.status)
    # print(res.result)
    if res.status == "SUCCESS" and res.result:
        result = str(res.result).split(",")
        num_success = result.pop(0)
        num_fail = result.pop(0)
        profile_fail = ','.join(result)
        return JsonResponse({
            "message": res.status,
            "num_success": num_success,
            "num_fail": num_fail,
            "profile_fail": profile_fail,
        })
    else:
        return JsonResponse({"message": res.status, })


@login_required
def assign_user_to_browser(request):
    if request.method == "POST":
        data = request.POST.copy()
        txt_user_ids = data['user_ids']
        if txt_user_ids:
            if request.user.is_superuser:
                qs = FingerBrowser.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = FingerBrowser.objects.order_by("-created_at").filter(assigned_users=request.user)
            _filter = FingerBrowserFilter(request=request, data=data, queryset=qs)
            user_ids = [int(t) for t in txt_user_ids.split(",")]
            for obj_browser in _filter.qs:
                for user_id in user_ids:
                    obj_browser.assigned_users.add(user_id)

        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def bulk_delete_assign_user_to_browser(request):
    if request.method == "POST":
        data = request.POST.copy()
        txt_user_ids = data['user_ids']
        if txt_user_ids:
            if request.user.is_superuser:
                qs = FingerBrowser.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = FingerBrowser.objects.order_by("-created_at").filter(assigned_users=request.user)
            _filter = FingerBrowserFilter(request=request, data=data, queryset=qs)
            user_ids = [int(t) for t in txt_user_ids.split(",")]
            for obj_browser in _filter.qs:
                for user_id in user_ids:
                    obj_browser.assigned_users.remove(user_id)

        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def export_csv_browser(request):
    return csv_export_browser_with_filter(request)


@login_required
def bulk_edit_browser(request):
    if request.method == "POST":
        data = request.POST.copy()
        proxy_type = data['bulk_proxy_type']
        proxy_port = data['bulk_proxy_port']
        proxy_user = data['bulk_proxy_user']
        proxy_pass = data['bulk_proxy_pass']
        browser_type = data['bulk_browser_type']
        note = data['bulk_note']
        tag = data['tag']
        proxy_ip = data['bulk_proxy_ip']
        if tag or proxy_type or proxy_port or proxy_user or proxy_pass or browser_type or note or proxy_ip:
            if request.user.is_superuser:
                qs = FingerBrowser.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = FingerBrowser.objects.order_by("-created_at").filter(assigned_users=request.user)
            _filter = FingerBrowserFilter(request=request, data=data, queryset=qs)

            bulk_tags = tag.split(',')

            for obj_browser in _filter.qs:
                if note:
                    obj_browser.note = note
                if proxy_type:
                    obj_browser.proxy_type = proxy_type
                if proxy_port:
                    obj_browser.proxy_port = proxy_port
                if proxy_user:
                    obj_browser.proxy_user = proxy_user
                if proxy_pass:
                    obj_browser.proxy_pass = proxy_pass
                if browser_type:
                    obj_browser.browser_type = browser_type
                if proxy_ip:
                    if KDPAccount.objects.filter(browser=obj_browser).exists():
                        obj_account_kdp = KDPAccount.objects.filter(browser=obj_browser).first()
                        KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                         account_kdp=f"{obj_account_kdp.id}-{obj_account_kdp.username}",
                                                         type='change_proxy', value_old=obj_browser.proxy_ip,
                                                         value_new=proxy_ip)
                    obj_browser.proxy_ip = proxy_ip
                if tag:
                    for _tag in bulk_tags:
                        if BrowserTag.objects.filter(name=_tag).exists():
                            obj_tag = BrowserTag.objects.get(name=_tag)
                        else:
                            obj_tag = BrowserTag.objects.create(name=tag, slug=slugify(tag))
                        obj_browser.tags.add(obj_tag)
                obj_browser.save()
        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "failed"})

    return csv_export_browser_with_filter(request=request)


# @login_required
@superuser_required
def bulk_delete_browser(request):
    if request.method == "POST":
        data = request.POST.copy()
        if request.user.is_superuser:
            qs = FingerBrowser.objects.order_by("-created_at").all()
        else:
            data['user_by'] = request.user.id
            qs = FingerBrowser.objects.order_by("-created_at").filter(Q(user=request.user))
        _filter = FingerBrowserFilter(request=request, data=data, queryset=qs)
        _filter.qs.delete()
        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def sync_finger(request):
    data = request.GET.copy()
    return render(request, 'browser/sync_finger.html')


@login_required
def background_sync_user(request):
    data = request.GET.copy()
    sync_users = data['sync_user']
    process = sync_user.delay(sync_users)
    task_id = process.id
    return JsonResponse({"task_id": task_id})


@login_required
def sync_user_status(request):
    data = request.GET.copy()
    task_id = data['task_id']
    res = AsyncResult(str(task_id))
    return JsonResponse({"message": res.status})


@login_required
def background_sync_all_user(request):
    data = request.GET.copy()
    sync_all_users = data['sync_all_user']
    if sync_all_users:
        process = sync_all_user.delay()
        task_id = process.id
    return JsonResponse({"task_id": task_id})


@login_required
def sync_all_user_status(request):
    data = request.GET.copy()
    task_id = data['task_id']
    res = AsyncResult(str(task_id))
    return JsonResponse({"message": res.status})


@login_required
def bulk_delete_browser_tag(request):
    if request.method == "POST":
        data = request.POST.copy()
        delete_tag = data['delete_tag']
        if delete_tag:
            if request.user.is_superuser or request.user.role == "leader":
                qs = FingerBrowser.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = FingerBrowser.objects.order_by("-created_at").filter(assigned_users=request.user)
            _filter = FingerBrowserFilter(request=request, data=data, queryset=qs)

            dict_tag = delete_tag.split(',')

            for obj_browser in _filter.qs:
                for _tag in dict_tag:
                    obj_tag = BrowserTag.objects.get(slug=slugify(_tag))
                    obj_browser.tags.remove(obj_tag)
            return JsonResponse({"message": "success"})
        else:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def get_info_browser(request):
    data = request.GET.copy()
    browser_id = data['browser_id']
    obj_browser = FingerBrowser.objects.filter(id=browser_id).first()
    if request.user.is_superuser:
        return JsonResponse(
            {
                "id": obj_browser.id,
                "firebase_id": obj_browser.firebase_id,
                "proxy_type": obj_browser.proxy_type,
                "proxy_ip": obj_browser.proxy_ip,
                "proxy_port": obj_browser.proxy_port,
                "proxy_user": obj_browser.proxy_user,
                "proxy_pass": obj_browser.proxy_pass,
                "profile_name": obj_browser.profile_name,
                "browser_type": obj_browser.browser_type,
                "assigned_users": list(obj_browser.assigned_users.all().values('id', 'username')),
                "tags": list(obj_browser.tags.all().values('name')),
                "note": obj_browser.note,
            }
        )
    else:
        return JsonResponse(
            {
                "id": obj_browser.id,
                "firebase_id": obj_browser.firebase_id,
                "proxy_type": obj_browser.proxy_type,
                "proxy_ip": obj_browser.proxy_ip,
                "proxy_port": obj_browser.proxy_port,
                "profile_name": obj_browser.profile_name,
                "browser_type": obj_browser.browser_type,
                "assigned_users": list(obj_browser.assigned_users.all().values('id', 'username')),
                "tags": list(obj_browser.tags.all().values('name')),
                "note": obj_browser.note,
            }
        )


@login_required
def update_browser(request):
    if request.method == "POST":
        data = request.POST.copy()
        browser_id = data['id']
        obj_browser = FingerBrowser.objects.filter(id=browser_id).first()
        if obj_browser:
            obj_browser.proxy_type = data['proxy_type']
            if obj_browser.proxy_ip != data['proxy_ip']:
                obj_browser.proxy_ip = data['proxy_ip']
                obj_account_kdp = KDPAccount.objects.filter(browser=obj_browser).first()
                if obj_account_kdp:
                    KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                     account_kdp=f"{obj_account_kdp.id}-{obj_account_kdp.username}",
                                                     type='change_proxy', value_old=obj_browser.proxy_ip,
                                                     value_new=data['proxy_ip'])
            obj_browser.proxy_port = data['proxy_port']
            if request.user.is_superuser:
                obj_browser.proxy_user = data['proxy_user']
                obj_browser.proxy_pass = data['proxy_pass']
            obj_browser.profile_name = data['profile_name']
            obj_browser.browser_type = data['browser_type']
            if data['note'] != 'null':
                obj_browser.note = data['note']
            obj_browser.save()

            # Handle Tags
            obj_browser.tags.clear()
            if data['tags']:
                tags = data['tags'].split(',')
                for tag in tags:
                    obj_tag = BrowserTag.objects.filter(name=tag).first()
                    if not obj_tag:
                        obj_tag = BrowserTag.objects.create(name=tag, slug=slugify(tag))
                    obj_browser.tags.add(obj_tag)

            # Handle Assign User
            try:
                obj_browser.assigned_users.clear()
            except:
                pass
            if data['assign_users']:
                assigned_users = data['assign_users'].split(',')
                for user_id in assigned_users:
                    obj_assign_user = User.objects.get(id=user_id)
                    obj_browser.assigned_users.add(obj_assign_user)
            return JsonResponse({"message": "Success"})
        else:
            return JsonResponse({"message": "Not Found Browser"})
    else:
        return JsonResponse({"message": "Page not found"})


@login_required
def delete_browser(request):
    if request.method == "POST":
        data = request.POST.copy()
        browser_id = data['id']
        if request.user.is_superuser:
            obj_browser = FingerBrowser.objects.filter(id=browser_id).first()
            obj_browser.delete()
        else:
            obj_browser = FingerBrowser.objects.filter(user=request.user, id=browser_id).first()
            if obj_browser:
                obj_browser.delete()
        return JsonResponse({"message": "Success"})
    else:
        return JsonResponse({"message": "Page not found"})


# @superuser_required
def delete_finger_empty():
    try:
        obj_browser = FingerBrowser.objects.filter(Q(profile_name__isnull=True) | Q(profile_name=''))
        if obj_browser:
            obj_browser.delete()
        send_noti_telegram(msg=f"Clear FingerBrowser empty : COMPLETED")
    except Exception as e:
        print(e)
        send_noti_telegram(msg=f"Clear FingerBrowser empty : FAILED {e}")


@login_required()
def update_finger_ggsheets(request):
    if request.method == "POST":
        data = request.POST.copy()
        print(data)
        if 'sheets_id' in data:
            sheets_id = data['sheets_id']
            sheet_name = data['sheet_name']
            process_import = update_finger_ggsheet.delay(sheets_id, sheet_name)
            task_id = process_import.id
            return JsonResponse({"task_id": task_id})
    return JsonResponse({"message": "failed"})
@superuser_required
def convert_filter_to_id(request):
    if request.method == "POST":
        data = request.POST.copy()
        list_username = data['list_username']
        list_firebase_id = data['list_firebase_id']
        if list_username:
            list_username = list_username.lower().split(',')
            list_convert = ''
            list_convert_fail = ''
            for username in list_username:
                obj_acc = FingerBrowser.objects.filter(profile_name__icontains=username).first()
                if obj_acc:
                    list_convert += f"{obj_acc.id},"
                else:
                    if username:
                        list_convert_fail += f"{username},"
            return JsonResponse({"success": list_convert,
                                 "fail": list_convert_fail,
                                 "message": "successful"})
        elif list_firebase_id:
            list_firebase_id = list_firebase_id.split(',')
            list_convert = ''
            list_convert_fail = ''
            for firebase_id in list_firebase_id:
                obj_acc = FingerBrowser.objects.filter(firebase_id=firebase_id).first()
                if obj_acc:
                    list_convert += f"{obj_acc.id},"
                else:
                    if firebase_id:
                        list_convert_fail = f"{firebase_id},"
            return JsonResponse({"success": list_convert,
                                 "fail": list_convert_fail,
                                 "message": "successful"})
    return JsonResponse({"success": '',
                         "fail": '',
                         "message": "failed"})