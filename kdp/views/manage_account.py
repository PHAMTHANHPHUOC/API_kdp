import pandas
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count
from django.http import JsonResponse
from django.shortcuts import render
from django_tables2 import RequestConfig
from slugify import slugify

from browser.models import FingerBrowser
from finance.models import ReceivingBank
from kdp.filters import KDPManageAccountFilter, KDPAccountFilter
from kdp.models import KDPAccount, KDPTeam, KDPAccountHistory, KDPTag, KDPCriteriaTag
from kdp.tables import KDPManageAccountTable
from kdp.tasks.manage_account import bulk_assign_manage_accounts_to_users, bulk_delete_assign_manage_accounts_to_users
from newmoon.decorators import superuser_required
import gspread
from django.conf import settings
from oauth2client.service_account import ServiceAccountCredentials


User = get_user_model()


@superuser_required
def list_manage_kdp_account(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = (
            KDPAccount.objects.order_by("-created_at")
            .select_related("finance_bank__service")
            .prefetch_related(
                "kdpproduct_set", "kdpproductpublish_set", "mailservice_set"
            )
            .all()
        )
    else:
        data['user_by'] = request.user.id
        qs = (
            KDPAccount.objects.order_by("-created_at")
            .select_related("finance_bank__service")
            .prefetch_related(
                "kdpproduct_set", "kdpproductpublish_set", "mailservice_set"
            )
            .filter(assigned_users=request.user)
        )

    _filter = KDPManageAccountFilter(request=request, data=data, queryset=qs)
    table = KDPManageAccountTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=30)

    return render(
        request,
        'kdp/manage_account/manage_account.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@login_required
def assign_user_to_manage_account(request):
    if request.method == "POST":
        data = request.POST.copy()
        txt_user_ids = data['user_ids']
        if txt_user_ids:
            if request.user.is_superuser or request.user.role == 'leader':
                qs = KDPAccount.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = KDPAccount.objects.order_by("-created_at").filter(Q(user=request.user))

            _filter = KDPManageAccountFilter(request=request, data=data, queryset=qs)
    
            if _filter.qs.count() > 300:
                messages.success(request, "Se thong bao completed thong qua Notification Telegram")
                bulk_assign_manage_accounts_to_users.delay(request_user_id=request.user.id, data=data, txt_user_ids=txt_user_ids)
            else:
                bulk_assign_manage_accounts_to_users(request_user_id=request.user.id, data=data, txt_user_ids=txt_user_ids)

        return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@login_required
def bulk_edit_manage_account_kdp(request):
    if request.method == "POST":
        data = request.POST.copy()
        username = data['bulk_username']
        password = data['bulk_password']
        bank_num = data['bulk_bank_number']
        note = data['bulk_note']
        phone = data['bulk_phone']
        bod = data['bulk_bod']
        status = data['bulk_status']
        tags = data['bulk_tags']
        if username or password or bank_num or note or phone or bod or status or tags:
            if request.user.is_superuser:
                qs = KDPAccount.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = KDPAccount.objects.order_by("-created_at").filter(assigned_users=request.user)

            _filter = KDPManageAccountFilter(request=request, data=data, queryset=qs)

            bulk_tags = tags.split(',')

            for obj_account in _filter.qs:
                if username:
                    KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                     account_kdp=f"{obj_account.id}-{obj_account.username}",
                                                     type='change_username', value_old=obj_account.username,
                                                     value_new=username)
                    obj_account.username = username
                if password:
                    KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                     account_kdp=f"{obj_account.id}-{obj_account.username}",
                                                     type='change_password', value_old=obj_account.password,
                                                     value_new=password)
                    obj_account.password = password
                if bank_num:
                    check_bank_number = ReceivingBank.objects.filter(bank_number=bank_num).first()
                    if check_bank_number:
                        KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                         account_kdp=f"{obj_account.id}-{obj_account.username}",
                                                         type='change_banknumber', value_old=obj_account.bank_number,
                                                         value_new=bank_num)
                        obj_account.bank_number = bank_num
                        recent_receivingBank = ReceivingBank.objects.filter(kdp_accounts=obj_account)
                        if recent_receivingBank:
                            for receivingBank in recent_receivingBank:
                                receivingBank.kdp_accounts.remove(obj_account)
                                receivingBank.total_kdp_account = len(receivingBank.kdp_accounts.all())
                                receivingBank.save()
                        check_bank_number.kdp_accounts.add(obj_account)
                        check_bank_number.total_kdp_account = len(check_bank_number.kdp_accounts.all())
                        check_bank_number.save()
                    else:
                        return JsonResponse({"message": "banknumber_not_exists", "value": bank_num})
                if phone:
                    KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                     account_kdp=f"{obj_account.id}-{obj_account.username}",
                                                     type='change_phone', value_old=obj_account.phone,
                                                     value_new=phone)
                    obj_account.phone = phone
                if bod:
                    KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                     account_kdp=f"{obj_account.id}-{obj_account.username}",
                                                     type='change_bod', value_old=obj_account.bod,
                                                     value_new=bod)
                    obj_account.bod = bod
                if status:
                    KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                     account_kdp=f"{obj_account.id}-{obj_account.username}",
                                                     type='change_status', value_old=obj_account.status,
                                                     value_new=status)
                    obj_account.status = status
                    obj_account.is_care = False

                if note:
                    obj_account.note = note

                # Handle Tags
                if tags:
                    for _tag in bulk_tags:
                        if KDPTag.objects.filter(name=_tag).exists():
                            obj_tag = KDPTag.objects.get(name=_tag)
                        else:
                            obj_tag = KDPTag.objects.create(name=_tag, slug=slugify(_tag))
                        obj_account.tags.add(obj_tag)

                obj_account.save()
            return JsonResponse({"message": "success"})
        return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@superuser_required
def bulk_delete_manage_account_kdp(request):
    if request.method == "POST":
        data = request.POST.copy()
        qs = KDPAccount.objects.order_by("-created_at").all()
        _filter = KDPManageAccountFilter(request=request, data=data, queryset=qs)

        for obj_account in _filter.qs:
            KDPAccountHistory.objects.create(edited_by=request.user, action='delete',
                                             account_kdp=f"{obj_account.id}-{obj_account.username}", )
            obj_account.delete()
        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def bulk_delete_assign_user_to_manage_account(request):
    if request.method == "POST":
        data = request.POST.copy()
        txt_user_ids = data['user_ids']
        if txt_user_ids:
            if request.user.is_superuser or request.user.role == 'leader':
                qs = KDPAccount.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = KDPAccount.objects.order_by("-created_at").filter(Q(user=request.user))

            _filter = KDPManageAccountFilter(request=request, data=data, queryset=qs)
            if _filter.qs.count() > 300:
                messages.success(request, "Se thong bao completed thong qua Notification Telegram")
                bulk_delete_assign_manage_accounts_to_users.delay(request_user_id=request.user.id, data=data, txt_user_ids=txt_user_ids)
            else:
                bulk_delete_assign_manage_accounts_to_users(request_user_id=request.user.id, data=data, txt_user_ids=txt_user_ids)

        return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@login_required
def bulk_delete_manage_account_tag(request):
    if request.method == "POST":
        data = request.POST.copy()
        delete_tag = data['delete_tag']
        if delete_tag:
            if request.user.is_superuser or request.user.role == "leader":
                qs = KDPAccount.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = KDPAccount.objects.order_by("-created_at").filter(assigned_users=request.user)
            _filter = KDPManageAccountFilter(request=request, data=data, queryset=qs)

            dict_tag = delete_tag.split(',')

            for obj_acc in _filter.qs:
                for _tag in dict_tag:
                    obj_tag = KDPTag.objects.filter(slug=slugify(_tag)).first()
                    if obj_tag:
                        obj_acc.tags.remove(obj_tag)
            return JsonResponse({"message": "success"})
        else:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def get_all_tags_kdp(request):
    tags = KDPTag.objects.all().order_by("-id").values("name")
    return JsonResponse({"tags": list(tags)})


@login_required
def get_all_criteria_tags_kdp(request):
    data = request.GET.copy()
    # Get all tags Name
    tags = KDPCriteriaTag.objects.all().values('name')
    return JsonResponse({"tags": list(tags)})


@login_required
def bulk_edit_version(request):
    if request.method == "POST":
        data = request.POST.copy()
        sale_version = data['bulk_sale_version']
        auto_version = data['bulk_auto_version']
        if sale_version is not None and sale_version != "null":
            if request.user.is_superuser:
                qs = KDPAccount.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = KDPAccount.objects.order_by("-created_at").filter(assigned_users=request.user)

            _filter = KDPManageAccountFilter(request=request, data=data, queryset=qs)
            _filter.qs.update(download_sale_version=int(sale_version))

        if auto_version is not None and auto_version != "null":
            if request.user.is_superuser:
                qs = KDPAccount.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = KDPAccount.objects.order_by("-created_at").filter(assigned_users=request.user)

            _filter = KDPManageAccountFilter(request=request, data=data, queryset=qs)
            _filter.qs.update(auto_version=int(auto_version))

        return JsonResponse({"message": "successful"})
    else:
        return JsonResponse({"message": "failed"})


@superuser_required
def bulk_change_bank_number(request):
    if request.method == "POST":
        data = request.POST.copy()
        sheets_id = data['sheets_id']
        sheet_name = data['sheet_name']
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
        gc = gspread.authorize(creds)
        spreadsheet_id = sheets_id
        wks = gc.open_by_key(spreadsheet_id)
        worksheet = wks.worksheet(sheet_name)
        records = worksheet.get_all_records()
        for item in records:
            e_id = item.get('Eoffice_id', None)
            bank_number = item.get('BankNumber', None)
            if e_id:
                obj_acc = KDPAccount.objects.filter(id=e_id).first()
                _temporary = {}
                if obj_acc:
                    if not obj_acc.bank_number == str(bank_number):
                        _temporary = {'old': obj_acc.bank_number, 'new': bank_number}
                        obj_acc.bank_number = bank_number
                        re_bank = ReceivingBank.objects.filter(bank_number=bank_number).first()
                        if re_bank:
                            obj_acc.finance_bank = re_bank
                        obj_acc.save()
                        # History
                        KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                         account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                         type='change_banknumber', value_old=_temporary['old'],
                                                         value_new=_temporary['new'])
        return JsonResponse({"message": "successful"})
    else:
        return JsonResponse({"message": "failed"})


@superuser_required
def bulk_change_username(request):
    if request.method == "POST":
        data = request.POST.copy()
        sheets_id = data['sheets_id']
        sheet_name = data['sheet_name']
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
        gc = gspread.authorize(creds)
        spreadsheet_id = sheets_id
        wks = gc.open_by_key(spreadsheet_id)
        worksheet = wks.worksheet(sheet_name)
        records = worksheet.get_all_records()
        for item in records:
            id_eoffice = item.get('ID_Eoffice', None)
            username = item.get('Username', None)
            if id_eoffice:
                obj_acc = KDPAccount.objects.filter(id=id_eoffice).first()
                _temporary = {}
                if obj_acc:
                    if not obj_acc.username == str(username):
                        _temporary = {'old': obj_acc.username, 'new': username}
                        obj_acc.username = username
                        obj_acc.save()
                        # History
                        KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                         account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                         type='change_username', value_old=_temporary['old'],
                                                         value_new=_temporary['new'])
        return JsonResponse({"message": "successful"})
    else:
        return JsonResponse({"message": "failed"})


@superuser_required
def convert_filter_to_id(request):
    if request.method == "POST":
        data = request.POST.copy()
        list_username = data['list_username']
        list_firebase_id = data['list_firebase_id']
        if list_username:
            list_username = list_username.split(',')
            list_convert = ''
            list_convert_fail = ''
            for username in list_username:
                obj_acc = KDPAccount.objects.filter(username__icontains=username).first()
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
                obj_acc = KDPAccount.objects.filter(browser__firebase_id=firebase_id).first()
                if obj_acc:
                    list_convert += f"{obj_acc.id},"
                else:
                    if firebase_id:
                        list_convert_fail += f"{firebase_id},"
            return JsonResponse({"success": list_convert,
                                 "fail": list_convert_fail,
                                 "message": "successful"})
    return JsonResponse({"success": '',
                         "fail": '',
                         "message": "failed"})


@login_required
def total_status(request):
    if request.method == "POST":
        data = request.POST.copy()
        if request.user.is_superuser:
            qs = KDPAccount.objects.all()
        else:
            data['user_by'] = request.user.id
            user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
            qs = KDPAccount.objects.filter(team=user_team).order_by("-created_at")
        _filter = KDPAccountFilter(request=request, data=data, queryset=qs)
        list_status = _filter.qs.values('status').annotate(total=Count('status'))
        total_status = {}
        if list_status:
            df = pandas.DataFrame(list_status).get(["status", "total"]).groupby('status').sum().reset_index().to_dict(
                'records')
            for item in df:
                total_status[item["status"]] = round(item["total"], 2)
            return JsonResponse(total_status)
        else:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@superuser_required
def copy_account(request):
    if request.method == "POST":
        data = request.POST.copy()
        qs = KDPAccount.objects.order_by("-created_at").all()
        _filter = KDPManageAccountFilter(request=request, data=data, queryset=qs)
        list_account = _filter.qs.values_list('id', 'username', 'browser__firebase_id')
        _list = ""
        for arr_acc in list_account:
            _list += str(arr_acc[0]) + "\t" + str(arr_acc[1]) + "\t" + str(arr_acc[2]) + "\n"
        return JsonResponse({"values": _list})
    else:
        return JsonResponse({"values": "failed"})


@superuser_required
def bulk_change_browser(request):
    if request.method == "POST":
        data = request.POST.copy()
        sheets_id = data['sheets_id']
        sheet_name = data['sheet_name']
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
        gc = gspread.authorize(creds)
        spreadsheet_id = sheets_id
        wks = gc.open_by_key(spreadsheet_id)
        worksheet = wks.worksheet(sheet_name)
        records = worksheet.get_all_records()
        list_acc_failed = ""
        list_browser_failed = ""

        for item in records:
            account_id = item.get('account_ID', None)
            browser_id = item.get('browser_ID', None)
            print(account_id, browser_id)
            if account_id and browser_id:
                try:
                    obj_acc = KDPAccount.objects.filter(id=account_id).first()
                    if obj_acc:
                        try:
                            obj_finger = FingerBrowser.objects.filter(id=browser_id).first()
                            if obj_finger:
                                obj_acc.browser = obj_finger
                                obj_acc.save()
                            else:
                                list_browser_failed += f"{browser_id}, "
                        except:
                            list_browser_failed += f"{browser_id}, "
                    else:
                        list_acc_failed += f"{account_id}, "
                except:
                    list_acc_failed += f"{account_id}, "

        return JsonResponse({"message": "successful", "failed_account": list_acc_failed, "failed_finger": list_browser_failed})
    else:
        return JsonResponse({"message": "failed"})
