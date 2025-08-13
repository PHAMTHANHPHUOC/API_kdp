import time

import pandas
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import render
from django_tables2 import RequestConfig

from kdp.filters import KDPEmailFilter, KDPEmailForwardFilter
from kdp.models import KDPEmail, KDPEmailForward, KDPTeam
from kdp.tables import KDPEmailTable, KDPEmailForwardTable, KDPEmailForwardPublisherTable
from newmoon.decorators import role_required
from kdp.tasks.email_forward import import_email_forward_ggsheet

@login_required
@role_required(["leader", "publisher", "rnd", "sub_leader"])
def list_kdp_email(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = KDPEmail.objects.order_by("-created_at").all()
    else:
        data['user_by'] = request.user.id
        user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
        qs = KDPEmail.objects.filter(Q(kdp_account__team=user_team) | Q(email_forward__team=user_team)).order_by("-created_at")
        # qs = KDPEmail.objects.filter(kdp_account__assigned_users=request.user).order_by("-created_at")
    _filter = KDPEmailFilter(request=request, data=data, queryset=qs)
    table = KDPEmailTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=30)

    return render(
        request,
        'kdp/email/email.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@login_required
@role_required(["leader", "publisher", "rnd", "sub_leader"])
def list_email_forward(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = KDPEmailForward.objects.order_by("-created_at").all()
    else:
        data['user_by'] = request.user.id
        user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
        qs = KDPEmailForward.objects.order_by("-created_at").filter(team=user_team)
    _filter = KDPEmailForwardFilter(request=request, data=data, queryset=qs)
    if request.user.role == 'publisher' or request.user.role == 'leader' or request.user.role == 'rnd':
        table = KDPEmailForwardPublisherTable(_filter.qs)
    else:
        table = KDPEmailForwardTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)

    return render(
        request,
        'kdp/email_forward/email_forward.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@login_required
def create_email_forward(request):
    if request.method == "POST":
        data = request.POST.copy()
        username = data['username']
        password = data['password']
        note = data['note'] if data['note'] else ''
        team = data['team']
        if request.user.is_superuser:
            check_exists = KDPEmailForward.objects.filter(username=username).first()
            if not check_exists:
                created = KDPEmailForward.objects.create(username=username, password=password, note=note)
                if team:
                    obj_team = KDPTeam.objects.get(id=team)
                    created.team = obj_team
                    created.save()
            else:
                return JsonResponse({"message": "Email exists"})
        else:
            obj_team = KDPTeam.objects.filter(leader=request.user).first()
            if obj_team:
                check_exists = KDPEmailForward.objects.filter(username=username).first()
                if not check_exists:
                    KDPEmailForward.objects.create(username=username, password=password, note=note, team=obj_team)
                else:
                    return JsonResponse({"message": "Email exists"})
        return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@login_required
def get_info_email_forward(request):
    data = request.GET.copy()
    email_forward_id = data['email_forward_id']
    if request.user.is_superuser or request.user.role == "leader":
        obj_email_forward = KDPEmailForward.objects.get(id=email_forward_id)
        return JsonResponse({"id": obj_email_forward.id,
                             "username": obj_email_forward.username,
                             "password": obj_email_forward.password,
                             "note": obj_email_forward.note})
    return JsonResponse({"message": "failed"})


@login_required
def update_email_forward(request):
    if request.method == "POST":
        if request.user.is_superuser or request.user.role == "leader":
            data = request.POST.copy()
            id = data['id']
            username = data['username']
            password = data['password']
            note = data['note']
            obj_email_forward = KDPEmailForward.objects.get(id=id)
            obj_email_forward.username = username
            obj_email_forward.password = password
            obj_email_forward.note = note
            obj_email_forward.save()
            return JsonResponse({"message": "success"})
        return JsonResponse({"message": "failed"})
    return JsonResponse({"message": "failed"})


@login_required
def delete_email_forward(request):
    if request.method == "POST":
        if request.user.is_superuser:
            data = request.POST.copy()
            id = data['id']
            obj_email = KDPEmailForward.objects.get(id=id)
            obj_email.delete()
            return JsonResponse({"message": "success"})
        return JsonResponse({"message": "failed"})
    return JsonResponse({"message": "failed"})


@login_required()
def import_email_fw_to_sheets(request):
    if request.method == "POST":
        data = request.POST.copy()
        if 'sheets_id' in data:
            sheets_id = data['sheets_id']
            sheet_name = data['sheet_name']
            process_import = import_email_forward_ggsheet.delay(sheets_id, sheet_name)
            task_id = process_import.id
            return JsonResponse({"task_id": task_id})
    return JsonResponse({"message": "failed"})


@login_required
def get_info_email(request):
    data = request.GET.copy()
    email_id = data['email_id']
    if request.user.is_superuser \
            or request.user.role == "leader" \
            or request.user.role == "publisher"\
            or request.user.role == "rnd":
        obj_email = KDPEmail.objects.get(id=email_id)
        try:
            team = obj_email.kdp_account.team.name
        except:
            team = ""
        try:
            account = obj_email.kdp_account.username
        except:
            account = ""
        try:
            email_forward = obj_email.email_forward.username
        except:
            email_forward = ""
        return JsonResponse({"id": obj_email.id,
                             "kdp_account": account,
                             "team": team,
                             "email_forward": email_forward,
                             "name": obj_email.name,
                             "title": obj_email.title,
                             "content": obj_email.content,
                             "status": obj_email.status,
                             "date": obj_email.date.strftime('%b %d, %Y, %H:%M %p')
                             })
    return JsonResponse({"message": "failed"})


@login_required
def get_status_email(request):
    if request.user.is_superuser \
            or request.user.role == "leader" \
            or request.user.role == "publisher"\
            or request.user.role == "rnd":
        list_status = KDPEmail.objects.order_by().values('status').distinct()
        result = []
        for status in list_status:
            if status['status']:
                text = status['status'].replace("_", " ").capitalize()
                result.append({'value': status['status'], 'text': text})
    return JsonResponse({"result": result})


@login_required
def update_email(request):
    if request.method == "POST":
        if request.user.is_superuser \
                or request.user.role == "leader" \
                or request.user.role == "publisher"\
                or request.user.role == "rnd":
            data = request.POST.copy()
            id = data['id']
            status = data['status']
            obj_email = KDPEmail.objects.get(id=id)
            obj_email.status = status
            obj_email.save()
            return JsonResponse({"message": "success"})
        return JsonResponse({"message": "failed"})
    return JsonResponse({"message": "failed"})


@login_required
def cal_table_email_general(request):
    if request.method == "POST":
        data = request.POST.copy()
        is_run = False
        for key, value in data.items():
            if value and not key == 'csrfmiddlewaretoken':
                is_run = True
                break
        if is_run:
            if request.user.is_superuser:
                qs = KDPEmail.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                qs = KDPEmail.objects.filter(Q(kdp_account__team=user_team) | Q(email_forward__team=user_team)).order_by(
                    "-created_at")
            _filter = KDPEmailFilter(request=request, data=data, queryset=qs)

            list_email = _filter.qs.values('kdp_account__team__name',
                                           'kdp_account__username',
                                           'name',
                                           'email_forward__username',
                                           'email_forward__team__name').distinct()

            df = pandas.DataFrame(list_email).drop_duplicates()
            total = df.reset_index()
            email_list = total.to_dict('records')
            return JsonResponse({'result': list(email_list)})
        else:
            return JsonResponse({'message': 'Failed'})
    return JsonResponse({'message': 'Failed'})
