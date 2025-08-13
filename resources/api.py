from kdp.models import KDPAccount, KDPTeam
from ninja import Router
from resources.models import MailService, Supplier
from resources.schema import ErrorResponse, MailServiceTotalUnitsSoldOut, MailServiceUpdateIn, MailServiceUpdateOut


router = Router()
public_router = Router()


@router.get(
    "/mail_services/{username}/total_units_sold", response={200: MailServiceTotalUnitsSoldOut, 403: ErrorResponse, 404: ErrorResponse}
)
@public_router.get(
    "/mail_services/{username}/total_units_sold", response={200: MailServiceTotalUnitsSoldOut, 403: ErrorResponse, 404: ErrorResponse}
)
def get_mail_service_total_units_sold_by_username(request, username):
    if not request.auth.is_superuser:
        return 403, {"message": "Permission denied"}

    mail_service_qs = MailService.objects.filter(username=username)
    if not mail_service_qs.exists():
        return 404, {"message": "Mail service not found"}

    mail_service = mail_service_qs.first()
    if not mail_service.kdp_account:
        return 404, {"message": "Mail service does not have a KDP account"}

    all_time = mail_service.kdp_account.total_units_sold_all_time
    last_3m = mail_service.kdp_account.total_units_sold_3m
    last_6m = mail_service.kdp_account.total_units_sold_6m
    last_12m = mail_service.kdp_account.total_units_sold_12m
    out = {
        "all_time": all_time,
        "last_3_months": last_3m,
        "last_6_months": last_6m,
        "last_12_months": last_12m,
    }

    return 200, out


@router.put(
    "/mail_services/{username}", response={200: MailServiceUpdateOut, 403: ErrorResponse, 404: ErrorResponse}
)
@public_router.put(
    "/mail_services/{username}", response={200: MailServiceUpdateOut, 403: ErrorResponse, 404: ErrorResponse}
)
def update_mail_service(request, username: str, payload: MailServiceUpdateIn):
    if not request.auth.is_superuser:
        return 403, {"message": "Permission denied"}

    mail_service_qs = MailService.objects.filter(username=username)
    if not mail_service_qs.exists():
        return 404, {"message": "Mail service not found"}

    mail_service = mail_service_qs.first()
    
    if payload.username:
        mail_service.username = payload.username
    
    if payload.password:
        mail_service.password = payload.password
        
    if payload.mail_2fa:
        mail_service.mail_2fa = payload.mail_2fa
    
    if payload.type:
        mail_service.type = payload.type
        
    if payload.note:
        mail_service.note = payload.note
        
    if payload.recovery:
        mail_service.recovery = payload.recovery
        
    if payload.status:
        mail_service.status = payload.status
        
    if payload.scan_status:
        mail_service.scan_status = payload.scan_status
        
    if payload.supplier:
        suppliers = Supplier.objects.filter(name=payload.supplier)
        if suppliers.exists():
            mail_service.supplier = suppliers.first()
        
    if payload.team:
        teams = KDPTeam.objects.filter(name=payload.team)
        if teams.exists():
            mail_service.team = teams.first()

    if payload.kdp_account:
        accounts = KDPAccount.objects.filter(username=payload.kdp_account)
        if accounts.exists():
            mail_service.kdp_account = accounts.first()
            
    mail_service.save()
    
    response_data = {
        "username": mail_service.username,
        "password": mail_service.password,
        "mail_2fa": mail_service.mail_2fa,
        "type": mail_service.type,
        "note": mail_service.note,
        "recovery": mail_service.recovery,
        "supplier": mail_service.supplier.name if mail_service.supplier else None,
        "status": mail_service.status,
        "scan_status": mail_service.scan_status,
        "team": mail_service.team.name if mail_service.team else None,
        "kdp_account": mail_service.kdp_account.username if mail_service.kdp_account else None
    }

    return 200, response_data
