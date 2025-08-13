from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render
from django_tables2 import RequestConfig

from kdp.api import assign_kdps
from kdp.filters import KDPTeamFilter, KDPTeamDetailFilter, KDPManageAccountFilter
from kdp.models import KDPTeam, KDPAccount
from kdp.tables import KDPTeamTable, KDPTeamDetailTable
from newmoon.decorators import superuser_required

User = get_user_model()


@login_required
def list_kdp_team(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = KDPTeam.objects.order_by("-created_at").all()
    else:
        data['user_by'] = request.user.id
        qs = KDPTeam.objects.order_by("-created_at").filter(Q(leader=request.user))
    _filter = KDPTeamFilter(request=request, data=data, queryset=qs)
    table = KDPTeamTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)

    return render(
        request,
        'kdp/team.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@login_required
def detail_kdp_team(request):
    data = request.GET.copy()
    if not data:
        return render(request, '404.html')
    team_id = data['team_id']
    if request.user.is_superuser or request.user.role == "leader":
        qs = User.objects.all()
        obj_team = KDPTeam.objects.filter(id=team_id).first()
        if obj_team:
            qs = User.objects.filter(username__in=obj_team.assigned_users.values_list('username'))
    else:
        return render(request, '404.html')
    _filter = KDPTeamDetailFilter(request=request, data=data, queryset=qs)
    table = KDPTeamDetailTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)

    return render(
        request,
        'kdp/team_detail.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
            'team': obj_team,
        },
    )


@login_required
def get_info_kdp_team(request):
    data = request.GET.copy()
    team_id = data['team_id']
    if request.user.is_superuser or request.user.role == 'leader':
        if team_id:
            obj_team = KDPTeam.objects.filter(id=team_id).first()
            if obj_team.leader:
                leader = {"id": obj_team.leader.id, "username": obj_team.leader.username}
            else:
                leader = ""
            if obj_team:
                return JsonResponse({
                    "id": obj_team.id,
                    "name": obj_team.name,
                    "code": obj_team.code,
                    "assign_user": list(obj_team.assigned_users.all().values('id', 'username')),
                    "leader": leader,
                })
    else:
        return JsonResponse({"message": "failed"})


@login_required
def update_kdp_team(request):
    if request.method == "POST":
        data = request.POST.copy()
        if request.user.is_superuser or request.user.role == 'leader':
            obj_team = KDPTeam.objects.filter(id=data['id']).first()
            if obj_team:
                if data['assign_users']:
                    assigned_users = data['assign_users'].split(',')
                    exists = ""
                    for user_id in assigned_users:
                        obj_assign_user = User.objects.filter(id=user_id).first()
                        check_exists_assign = KDPTeam.objects.filter(
                            assigned_users__username=obj_assign_user.username).first()
                        if not check_exists_assign:
                            obj_team.assigned_users.add(obj_assign_user)
                        else:
                            exists += f"{obj_assign_user.username} exist in Team : {check_exists_assign.name} - {check_exists_assign.code} , "
                    return JsonResponse({"message": "success", "exists": exists})
            else:
                return JsonResponse({"message": "Team not found"})
        else:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def delete_member_kdp_team(request):
    if request.method == "POST":
        data = request.POST.copy()
        member_id = data['member_id']
        if request.user.is_superuser or request.user.role == 'leader':
            obj_team = KDPTeam.objects.filter(id=data['id']).first()
            if member_id:
                obj_team.assigned_users.remove(member_id)
            return JsonResponse({"message": "success"})
        else:
            return JsonResponse({"message": "unauthorized"})
    else:
        return JsonResponse({"message": "failed"})


@superuser_required
def bulk_kdp_team(request):
    if request.method == "POST":
        data = request.POST.copy()
        team_id = data['team_id']
        if request.user.is_superuser:
            qs = KDPAccount.objects.order_by("-created_at").all()
        else:
            data['user_by'] = request.user.id
            qs = KDPAccount.objects.order_by("-created_at").filter(assigned_users=request.user)

        _filter = KDPManageAccountFilter(request=request, data=data, queryset=qs)
        obj_team = KDPTeam.objects.filter(id=team_id).first()
        if obj_team:
            _filter.qs.update(team=obj_team)
            for obj_acc in _filter.qs:
                obj_acc.assigned_users.clear()
                obj_acc.assigned_users.add(obj_acc.user)

        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def get_user_in_team(request):
    try:
        if request.user.is_superuser:
            list_user = User.objects.all().values('id', 'username', 'email')
            return JsonResponse({"result": list(list_user)})
        else:
            team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
            if team:
                team_name = team.name
                _list_user = KDPTeam.objects.filter(name__icontains=team_name).values_list('assigned_users__id',
                                                                                           'assigned_users__username',
                                                                                           'assigned_users__email')
                list_user = []
                for item in _list_user:
                    data = {'id': item[0], 'username': item[1], 'email': item[2]}
                    list_user.append(data)

                leader = KDPTeam.objects.filter(name__icontains=team_name).first().leader

                list_user.append({'id': leader.id, 'username': leader.username, 'email': leader.email})

                return JsonResponse({"result": list_user})
            return JsonResponse({"result": {'id': 'error', 'username': 'error', 'email': 'error'}})
    except Exception as e:
        print(e)
        return JsonResponse({"result": {'id': 'error', 'username': 'error', 'email': 'error'}})


@login_required()
def list_team(request):
    data = request.GET.copy()
    obj_team = KDPTeam.objects.all()
    _filter_team = obj_team.values('name')
    return JsonResponse({"team": list(_filter_team)})
