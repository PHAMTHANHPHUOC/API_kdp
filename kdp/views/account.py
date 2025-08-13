import pandas
from celery.result import AsyncResult
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseRedirect
from django.shortcuts import render, redirect
from django_tables2 import RequestConfig
from django.db.models import Count, Q, F
from slugify import slugify
from django.urls import reverse
from browser.models import FingerBrowser
from finance.models import ReceivingBank
from kdp.filters import KDPAccountFilter
from kdp.models import KDPAccount, KDPTeam, KDPAccountHistory, KDPTag
from kdp.tables import KDPAccountTable
from newmoon.decorators import superuser_required, role_required
from ..tasks.account import assign_accounts_to_users, import_account_kdp_csv, import_kdp_account_ggsheet, resources_manage_accounts_export_csv_task
from ..csv.account_client import export_csv_account_client_with_filter as csv_export_account_client_with_filter

User = get_user_model()


@login_required
def list_kdp_account(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = (
            KDPAccount.objects.order_by("-created_at")
            .prefetch_related(
                "kdpproduct_set", "kdpproductpublish_set", "mailservice_set"
            )
            .all()
        )
    else:
        data['user_by'] = request.user.id
        qs = (
            KDPAccount.objects.order_by("-created_at")
            .prefetch_related(
                'kdpproduct_set', 'kdpproductpublish_set', 'mailservice_set'
            )
            .filter(assigned_users=request.user)
        )

    _filter = KDPAccountFilter(request=request, data=data, queryset=qs)
    table = KDPAccountTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)
    return render(
        request,
        'kdp/accounts.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@login_required
def create_account_kdp(request):
    fingers = FingerBrowser.objects.values(value=F('id'), text=F('profile_name'))
    return render(
        request,
        'kdp/create_accounts.html',
        {
            'browser': list(fingers),
        },
    )


@login_required
def assign_user_to_account(request):
    if request.method == "POST":
        data = request.POST.copy()
        txt_user_ids = data['user_ids']
        if txt_user_ids:
            if request.user.is_superuser or request.user.role == 'leader':
                qs = KDPAccount.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = KDPAccount.objects.order_by("-created_at").filter(Q(user=request.user))
                
            _filter = KDPAccountFilter(request=request, data=data, queryset=qs)
            if _filter.qs.count() > 300:
                messages.success(request, "Se thong bao completed thong qua Notification Telegram")
                assign_accounts_to_users.delay(request_user_id=request.user.id, data=data, txt_user_ids=txt_user_ids)
            else:
                assign_accounts_to_users(request_user_id=request.user.id, data=data, txt_user_ids=txt_user_ids)

        return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@login_required
def bulk_delete_assign_user_to_account(request):
    if request.method == "POST":
        data = request.POST.copy()
        txt_user_ids = data['user_ids']
        if txt_user_ids:
            if request.user.is_superuser or request.user.role == 'leader':
                qs = KDPAccount.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = KDPAccount.objects.order_by("-created_at").filter(Q(user=request.user))

            _filter = KDPAccountFilter(request=request, data=data, queryset=qs)
            # print(_filter.qs.count())
            user_ids = [int(t) for t in txt_user_ids.split(",")]
            for obj_account in _filter.qs:
                for user_id in user_ids:
                    obj_account.assigned_users.remove(user_id)
                    _assign_user = User.objects.filter(id=user_id).first()
                    KDPAccountHistory.objects.create(edited_by=request.user, action='delete',
                                                     account_kdp=f"{obj_account.id}-{obj_account.username}",
                                                     type='change_assign_user',
                                                     value_old=f'{_assign_user.id}-{_assign_user.username}')

        return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@login_required
def bulk_edit_account_kdp(request):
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

            _filter = KDPAccountFilter(request=request, data=data, queryset=qs)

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
                if bulk_tags:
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


@login_required
def import_csv_account_kdp(request):
    data = {}
    if "GET" == request.method:
        return render(request, "kdp/import_account_kdp_by_csv.html", data)
        # if not GET, then proceed
    else:
        csv_file = request.FILES["csv_file"]
        if not csv_file.name.endswith('.csv'):
            messages.error(request, 'File is not CSV type')
            return HttpResponseRedirect(reverse("kdp:import_account_kdp"))

        file_data = csv_file.read().decode("utf-8")
        username = request.user.username
        process_import = import_account_kdp_csv.delay(file_data, username)
        task_id = process_import.id
        return render(request, "kdp/import_account_kdp_by_csv.html", context={"task_id": task_id})


@login_required
def import_account_kdp_status(request):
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


@superuser_required
def bulk_delete_account_kdp(request):
    if request.method == "POST":
        data = request.POST.copy()
        qs = KDPAccount.objects.order_by("-created_at").all()
        _filter = KDPAccountFilter(request=request, data=data, queryset=qs)

        for obj_account in _filter.qs:
            KDPAccountHistory.objects.create(edited_by=request.user, action='delete',
                                             account_kdp=f"{obj_account.id}-{obj_account.username}", )
            obj_account.delete()
        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def bulk_delete_account_tag(request):
    if request.method == "POST":
        data = request.POST.copy()
        delete_tag = data['delete_tag']
        if delete_tag:
            if request.user.is_superuser or request.user.role == "leader":
                qs = KDPAccount.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = KDPAccount.objects.order_by("-created_at").filter(assigned_users=request.user)
            _filter = KDPAccountFilter(request=request, data=data, queryset=qs)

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
def resources_manage_accounts_export_csv_view(request):
    data = request.GET.copy()
    messages.success(request, "Se thong bao completed thong qua Notification Telegram")
    resources_manage_accounts_export_csv_task.delay(request_user_id=request.user.id, data=data)


    base_url = reverse("kdp:list_manage_account")
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"
    return redirect(url)


@login_required
@role_required(["leader"])
def export_csv_account_client_with_filter(request):
    return csv_export_account_client_with_filter(request=request)


@login_required
def get_info_kdp_account(request):
    data = request.GET.copy()
    account_id = data['account_id']
    if account_id:
        obj_acc = KDPAccount.objects.filter(id=account_id).first()
        if obj_acc:
            if request.user.is_superuser:
                return JsonResponse(
                    {"id": obj_acc.id,
                     "user": obj_acc.user.username,
                     "username": obj_acc.username,
                     "password": obj_acc.password,
                     "google_2fa": obj_acc.google_2fa,
                     "bank_number": obj_acc.bank_number,
                     "phone": obj_acc.phone,
                     "bod": obj_acc.bod,
                     "status": obj_acc.status,
                     "tags": list(obj_acc.tags.all().values('name')),
                     "assign_user": list(obj_acc.assigned_users.all().values('id', 'username')),
                     "note": obj_acc.note,
                     }
                )
            elif request.user.role == 'leader' or request.user.role == "publisher":
                return JsonResponse(
                    {"id": obj_acc.id,
                     "user": obj_acc.user.username,
                     "username": obj_acc.username,
                     "bank_number": obj_acc.bank_number,
                     "phone": obj_acc.phone,
                     "bod": obj_acc.bod,
                     "status": obj_acc.status,
                     "tags": list(obj_acc.tags.all().values('name')),
                     "assign_user": list(obj_acc.assigned_users.all().values('id', 'username')),
                     "note": obj_acc.note,
                     }
                )
            else:
                return JsonResponse(
                    {"id": obj_acc.id,
                     "user": obj_acc.user.username,
                     "username": obj_acc.username,
                     "note": obj_acc.note,
                     }
                )
        else:
            return JsonResponse({"message": "Not Found Account KDP"})
    else:
        return JsonResponse({"message": "Empty ID Account KDP"})


@login_required
def update_kdp_account(request):
    if request.method == "POST":
        data = request.POST.copy()
        obj_acc = KDPAccount.objects.filter(id=data['id']).first()
        if request.user.is_superuser or request.user.role == 'leader' or request.user.role == "publisher":
            if obj_acc.username != data['username']:
                check_exists_acc_username = KDPAccount.objects.filter(username=data['username']).first()
                if not check_exists_acc_username:
                    KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                     account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                     type='change_username', value_old=obj_acc.username,
                                                     value_new=data['username'])
                    obj_acc.username = data['username']
                else:
                    return JsonResponse({"message": "username_exists", "value": data['username']})
            if request.user.is_superuser:
                if obj_acc.password != data['password']:
                    KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                     account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                     type='change_password', value_old=obj_acc.password,
                                                     value_new=data['password'])
                    obj_acc.password = data['password']
                if obj_acc.google_2fa != data['google_2fa']:
                    KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                     account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                     type='change_2fa', value_old=obj_acc.google_2fa,
                                                     value_new=data['google_2fa'])
                    obj_acc.google_2fa = data['google_2fa']

            if obj_acc.bank_number != data['bank_number']:
                check_bank_number = ReceivingBank.objects.filter(bank_number=data['bank_number']).first()
                if check_bank_number:
                    KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                     account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                     type='change_banknumber', value_old=obj_acc.bank_number,
                                                     value_new=data['bank_number'])
                    obj_acc.bank_number = data['bank_number']
                    obj_acc.finance_bank = check_bank_number
                    recent_receivingBank = ReceivingBank.objects.filter(kdp_accounts=obj_acc)
                    if recent_receivingBank:
                        for receivingBank in recent_receivingBank:
                            receivingBank.kdp_accounts.remove(obj_acc)
                            receivingBank.total_kdp_account = len(receivingBank.kdp_accounts.all())
                            receivingBank.save()
                    check_bank_number.kdp_accounts.add(obj_acc)
                    check_bank_number.total_kdp_account = len(check_bank_number.kdp_accounts.all())
                    check_bank_number.save()
                else:
                    return JsonResponse({"message": "banknumber_not_exists", "value": data['bank_number']})
            if data['phone'] != 'null':
                if obj_acc.phone != data['phone']:
                    KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                     account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                     type='change_phone', value_old=obj_acc.phone,
                                                     value_new=data['phone'])
                    obj_acc.phone = data['phone']

            if data['bod'] != 'null':
                if obj_acc.bod:
                    if obj_acc.bod.strftime('%Y-%m-%d') != data['bod']:
                        KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                         account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                         type='change_pod', value_old=obj_acc.bod,
                                                         value_new=data['bod'])
                else:
                    if obj_acc.bod != data['bod']:
                        KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                         account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                         type='change_pod', value_old=obj_acc.bod,
                                                         value_new=data['bod'])
                        obj_acc.bod = data['bod']

            if obj_acc.status != data['status']:
                KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                 account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                 type='change_status', value_old=obj_acc.status,
                                                 value_new=data['status'])
                obj_acc.status = data['status']
                obj_acc.is_care = False

            obj_acc.note = data['note']

            # Handle Tags
            obj_acc.tags.clear()
            if data['tags']:
                tags = data['tags'].split(',')
                for tag in tags:
                    obj_tag = KDPTag.objects.filter(name=tag).first()
                    if not obj_tag:
                        obj_tag = KDPTag.objects.create(name=tag, slug=slugify(tag))
                    obj_acc.tags.add(obj_tag)

            # Handle Assign User
            if data['assign_users']:
                assigned_users = data['assign_users'].split(',')
                all_assign_user = obj_acc.assigned_users.all()
                for _assign_user in all_assign_user:
                    if not str(_assign_user.id) in assigned_users:
                        obj_acc.assigned_users.remove(_assign_user)
                        KDPAccountHistory.objects.create(edited_by=request.user, action='delete',
                                                         account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                         type='change_assign_user',
                                                         value_old=f'{_assign_user.id}-{_assign_user.username}')

                for user_id in assigned_users:
                    obj_assign_user = User.objects.filter(id=user_id).first()
                    if obj_assign_user:
                        check_exists_assign = obj_acc.assigned_users.filter(username=obj_assign_user.username).first()
                        if not check_exists_assign:
                            obj_acc.assigned_users.add(obj_assign_user)
                            KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                                             account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                             type='change_assign_user',
                                                             value_new=f'{obj_assign_user.id}-{obj_assign_user.username}')
                            # handle assign team
                            try:
                                obj_team = KDPTeam.objects.get(leader=obj_assign_user)
                                if obj_acc.team:
                                    obj_acc.assigned_users.remove(obj_acc.team.leader)
                                    KDPAccountHistory.objects.create(edited_by=request.user, action='delete',
                                                                     account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                                     type='change_assign_user',
                                                                     value_old=f'{obj_acc.team.leader.id}-{obj_acc.team.leader.username}')
                                obj_acc.team = obj_team
                            except:
                                pass
            else:
                all_assign_user = obj_acc.assigned_users.all()
                obj_acc.assigned_users.clear()
                for _assign_user in all_assign_user:
                    KDPAccountHistory.objects.create(edited_by=request.user, action='delete',
                                                     account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                                     type='change_assign_user',
                                                     value_old=f'{_assign_user.id}-{_assign_user.username}')
            obj_acc.save()
        else:
            if data['note']:
                obj_acc.note = data['note']
                obj_acc.save()
        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "Page not found"})


@login_required
def delete_kdp_account(request):
    if request.method == "POST":
        data = request.POST.copy()
        if request.user.is_superuser:
            obj_acc = KDPAccount.objects.filter(id=data['id']).first()
            KDPAccountHistory.objects.create(edited_by=request.user, action='delete',
                                             account_kdp=f"{obj_acc.id}-{obj_acc.username}", )
            obj_acc.delete()
            return JsonResponse({"message": "success"})
        else:
            return JsonResponse({"message": "unauthorized"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def get_select_account(request):
    data = request.GET.copy()
    username = data['username']
    list_obj_account = KDPAccount.objects.filter(username__icontains=username)
    result = []
    if list_obj_account:
        for obj_acc in list_obj_account:
            result.append({'id': obj_acc.id, 'username': obj_acc.username})
        return JsonResponse({"result": result})
    return JsonResponse({'result': 'failed'})


@login_required()
def import_kdp_to_sheets(request):
    if request.method == "POST":
        data = request.POST.copy()
        if 'sheets_id' in data:
            sheets_id = data['sheets_id']
            sheet_name = data['sheet_name']
            user_create = request.user.username
            process_import = import_kdp_account_ggsheet.delay(sheets_id, sheet_name, user_create)
            task_id = process_import.id
            return JsonResponse({"task_id": task_id})
    return JsonResponse({"message": "failed"})


@login_required()
def total_status_account(request):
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
