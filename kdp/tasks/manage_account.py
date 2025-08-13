from django.contrib.auth import get_user_model
from django.db.models import Q

from kdp.filters import KDPManageAccountFilter
from kdp.models import KDPAccount, KDPAccountHistory, KDPTeam
from newmoon.celery import app
from newmoon.utils import send_noti_telegram


User = get_user_model()

@app.task(bind=True, name="bulk_assign_manage_accounts_to_users", queue="hard")
def bulk_assign_manage_accounts_to_users(self, request_user_id, data, txt_user_ids):
    send_noti_telegram(msg="Bulk Assign Manage Accounts To Users - START")
    
    try:
        user_ids = [int(t) for t in txt_user_ids.split(",")]
        request_user = User.objects.get(id=request_user_id)
        if request_user.is_superuser or request_user.role == 'leader':
            qs = KDPAccount.objects.order_by("-created_at").all()
        else:
            data['user_by'] = request_user.id
            qs = KDPAccount.objects.order_by("-created_at").filter(Q(user=request_user))
            
        _filter = KDPManageAccountFilter(data=data, queryset=qs)
        
        for obj_account in _filter.qs:
            for user_id in user_ids:
                obj_account.assigned_users.add(user_id)
                user_history = User.objects.filter(id=user_id).first()
                if user_history:
                    try:
                        obj_team = KDPTeam.objects.get(leader__id=user_id)
                        if obj_account.team and not obj_account.team.leader == user_history:
                            obj_account.assigned_users.remove(obj_account.team.leader)
                            KDPAccountHistory.objects.create(edited_by=request_user, action='delete',
                                                            account_kdp=f"{obj_account.id}-{obj_account.username}",
                                                            type='change_assign_user',
                                                            value_old=f'{obj_account.team.leader.id}-{obj_account.team.leader.username}')
                        obj_account.team = obj_team
                        obj_account.save()
                    except:
                        pass
                KDPAccountHistory.objects.create(edited_by=request_user, action='update',
                                                account_kdp=f"{obj_account.id}-{obj_account.username}",
                                                type='change_assign_user',
                                                value_new=f'{user_id}-{user_history.username}')
        
        send_noti_telegram(msg=f"Bulk Assign {_filter.qs.count()} Manage Accounts To Users - COMPLETED")
    
    except Exception as e:
        send_noti_telegram(msg=f"Bulk Assign Manage Accounts To Users - Error: {e}")
        

@app.task(bind=True, name="bulk_delete_assign_manage_accounts_to_users", queue="hard")
def bulk_delete_assign_manage_accounts_to_users(self, request_user_id, data, txt_user_ids):
    send_noti_telegram(msg="Bulk Delete Assign Manage Accounts To Users - START")
    
    try:
        request_user = User.objects.get(pk=request_user_id)
        user_ids = [int(t) for t in txt_user_ids.split(",")]

        if request_user.is_superuser or request_user.role == 'leader':
            qs = KDPAccount.objects.order_by("-created_at").all()
        else:
            data['user_by'] = request_user_id
            qs = KDPAccount.objects.order_by("-created_at").filter(Q(user=request_user))
            
        _filter = KDPManageAccountFilter( data=data, queryset=qs)
        
        for obj_account in _filter.qs:
            for user_id in user_ids:
                obj_account.assigned_users.remove(user_id)
                _assign_user = User.objects.filter(id=user_id).first()
                KDPAccountHistory.objects.create(edited_by=request_user, action='delete',
                                                account_kdp=f"{obj_account.id}-{obj_account.username}",
                                                type='change_assign_user',
                                                value_old=f'{_assign_user.id}-{_assign_user.username}')
        
        send_noti_telegram(msg=f"Bulk Delete Assign {_filter.qs.count()} Manage Accounts To Users - COMPLETED")
    
    except Exception as e:
        send_noti_telegram(msg=f"Bulk Delete Assign Manage Accounts To Users - ERROR: {e}")
        