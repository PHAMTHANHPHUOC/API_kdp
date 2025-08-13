# Standard library imports
import datetime
import json
import traceback
from typing import List

# Third-party library imports
from django.conf import settings
from django.db.models import Q
from django.http import HttpResponse
from ninja import Router, File, Query
from ninja.errors import HttpError
from ninja.files import UploadedFile
from ninja.pagination import paginate
from slugify import slugify
import pyotp

# Local imports
from browser.models import FingerBrowser
from browser.schema import CustomPageNumberPagination
from newmoon.firebase import realtime_db
from newmoon.utils import send_noti_telegram
from users.models import User
from .models import (
    KDPAccount,
    KDPDownloadSale,
    KDPDownloadSaleLog,
    KDPAccountHistory,
    KDPProduct,
    KDPTag,
    KDPTeam,
    KDPDownloadProductPublish,
    KDPProductPublish,
)
from .schema import (
    AccountLiteOut,
    ErrorResponse,
    KDPDownloadLogSchema,
    ModelKDPAccountSchemaOUT,
    KDPAccountSchemaUpdate,
    KDPAccountSchemaCreate,
    KDPAccountAPIFilters,
    ModelKDPProductSchemaOUT,
    KDPProductSchemaUpdate,
    KDPAccountSchemaUpdatePassword,
    KDPAccountSchemaUpdate2FA,
    KdpAccountsSchemaOut,
    ModelKDPTeamSchemaOUT,
    KdpDownloadSaleOut,
    KDPDownloadAPIFilters,
    KDPProductSchemaOUT,
    KDPProductAPIFilters,
    ModelKDPProductPublishSchemaOUT,
    KDPProductPublishAPIFilters,
    KDPProductPublishSchemaOUT,
    KDPProductPublishSchemaUpdate,
    AutomationProductSchemaUpdate,
    AutomationSaleSchemaUpdate,
)
from .tasks.kdp_download_sale import (
    handle_charts_and_reports,
    read_json_sale,
)
from .tasks.product_publish import (
    check_pending_records_task,
    read_json_product,
)

router = Router()
public_router = Router()


@router.get('/accounts', response=KdpAccountsSchemaOut)
@public_router.get('/accounts', response=KdpAccountsSchemaOut)
@paginate(CustomPageNumberPagination)
def list_accounts(request, filters: KDPAccountAPIFilters = Query(...), order_by: str = "id", direction: str = "desc",
                  **kwargs):
    if request.auth.is_superuser:
        _query = KDPAccount.objects.all()
    else:
        _query = KDPAccount.objects.filter(assigned_users=request.auth)

    if direction == "asc":
        _direction = ""
    else:
        _direction = "-"

    if order_by:
        _query = _query.order_by(f"{_direction}{order_by}")
    if filters.by_ids:
        list_ids = [int(_id.strip()) for _id in filters.by_ids]
        if list_ids:
            _query = _query.filter(pk__in=list_ids)
    if filters.by_usernames:
        list_usernames = [_username.strip() for _username in filters.by_usernames]
        if list_usernames:
            _query = _query.filter(username__in=list_usernames)
    if filters.id:
        _query = _query.filter(id=filters.id)
    if filters.firebase_id:
        _query = _query.filter(browser__firebase_id=filters.firebase_id)
    if filters.username:
        _query = _query.filter(username__icontains=filters.username)
    if filters.google_2fa:
        _query = _query.filter(google_2fa__icontains=filters.google_2fa)
    if filters.status:
        _query = _query.filter(status=filters.status)
    if filters.note:
        _query = _query.filter(note__icontains=filters.note)
    if filters.bank_number:
        _query = _query.filter(bank_number__icontains=filters.bank_number)
    if filters.phone:
        _query = _query.filter(phone__icontains=filters.phone)
    if filters.amazon_id:
        _query = _query.filter(amazon_id=filters.amazon_id)
    if filters.full_name:
        _query = _query.filter(full_name=filters.full_name)
    if filters.bank_country:
        _query = _query.filter(bank_country=filters.bank_country)
    if filters.bank_ending:
        _query = _query.filter(bank_ending=filters.bank_ending)
    if filters.download_sale_version is not None:
        _query = _query.filter(download_sale_version=filters.download_sale_version)
    if filters.auto_version is not None:
        _query = _query.filter(auto_version=filters.auto_version)
    if filters.tags:
        for tag in filters.tags.split(","):
            _query = _query.filter(tags__name=tag)
    if filters.proxy_ip:
        _query = _query.filter(browser__proxy_ip__icontains=filters.proxy_ip)
    if filters.proxy_port:
        _query = _query.filter(browser__proxy_port__icontains=filters.proxy_port)
    if filters.daily_date:
        list_daily_date = filters.daily_date.split(",")  # YYYY-MM-DD, YYYY-MM-DD
        if len(list_daily_date) == 2:
            _query = _query.filter(daily_date__range=(list_daily_date[0], list_daily_date[1]))
        elif len(list_daily_date) == 1:
            _query = _query.filter(daily_date=list_daily_date[0])
    return _query


@router.post("/xlsx")
@public_router.post("/xlsx")
def upload_sale(request, account_id: str, xfiles: List[UploadedFile] = File(...)):
    if account_id:
        obj_kdp_user = KDPAccount.objects.filter(id=account_id).first()
        if obj_kdp_user:
            for file in xfiles:
                sale_csv = None
                payment_csv = None
                sale_csv_name = None
                payment_csv_name = None
                print(file.name, file.content_type)
                try:
                    if "sale" in file.name.lower():
                        sale_csv = file
                        sale_csv_name = file.name
                    elif "payment" in file.name.lower():
                        payment_csv = file
                        payment_csv_name = file.name

                    obj_download = KDPDownloadSale.objects.create(
                        kdp_account=obj_kdp_user,
                        sale_csv=sale_csv,
                        sale_csv_name=sale_csv_name,
                        payment_csv=payment_csv,
                        payment_csv_name=payment_csv_name
                    )
                    print(obj_download)
                except:
                    print(traceback.print_exc())

        return {'message': 'success'}
    else:
        return HttpResponse("Invalid input", status_code=422)


@router.post("/download_sale/log/{kdp_account_id}")
@public_router.post("/download_sale/log/{kdp_account_id}")
def sale_log(request, kdp_account_id, log: KDPDownloadLogSchema):
    obj_kdp_account = KDPAccount.objects.filter(id=kdp_account_id).first()
    if obj_kdp_account:
        if log.log:
            KDPDownloadSaleLog.objects.create(
                kdp_account=obj_kdp_account,
                log=log.log,
                type=log.type
            )
            msg = f"[{log.type}] - {kdp_account_id}:{obj_kdp_account.username}: {log.log}"

            if "account terminate" in log.log.lower():
                if not obj_kdp_account.status == 'active':
                    if not obj_kdp_account.date_die:
                        obj_kdp_account.date_die = datetime.datetime.now()
                else:
                    obj_kdp_account.date_die = datetime.datetime.now()

                obj_kdp_account.status = "terminated"
                obj_kdp_account.download_sale_version = 0
                obj_kdp_account.save()
                # send notification telegram
                msg = f"[{log.type}] - {obj_kdp_account.username}: {log.log}"
            elif "account locked" in log.log.lower():
                if not obj_kdp_account.status == 'active':
                    if not obj_kdp_account.date_die:
                        obj_kdp_account.date_die = datetime.datetime.now()
                else:
                    obj_kdp_account.date_die = datetime.datetime.now()

                obj_kdp_account.status = "locked"
                obj_kdp_account.auto_version = 0
                obj_kdp_account.download_sale_version = 0
                obj_kdp_account.save()
                # send notification telegram
                msg = f"[{log.type}] - {obj_kdp_account.username}: {log.log}"
            elif "account closed" in log.log.lower():
                if not obj_kdp_account.status == 'active':
                    if not obj_kdp_account.date_die:
                        obj_kdp_account.date_die = datetime.datetime.now()
                else:
                    obj_kdp_account.date_die = datetime.datetime.now()

                if "can not download" in log.log.lower():
                    obj_kdp_account.status = "terminated"
                else:
                    obj_kdp_account.status = "closed"
                obj_kdp_account.auto_version = 0
                obj_kdp_account.download_sale_version = 0
                obj_kdp_account.save()
                # send notification telegram
                msg = f"[{log.type}] - {obj_kdp_account.username}: {log.log}"
            elif "account verify bank" in log.log.lower():
                obj_kdp_account.auto_version = 0
                obj_kdp_account.download_sale_version = 0
                obj_kdp_account.save()
                # send notification telegram
                msg = f"[{log.type}] - {obj_kdp_account.username}: {log.log}"

            send_noti_telegram(msg)

            return {"message": "success"}
    else:
        return HttpError(404, "Not Found KDP Account")


@router.get('/accounts/info/{account_id}', response={200: ModelKDPAccountSchemaOUT, 404: str})
@public_router.get('/accounts/info/{account_id}', response={200: ModelKDPAccountSchemaOUT, 404: str})
def get_info_account(request, account_id):
    obj_kdp_account = KDPAccount.objects.filter(pk=account_id).first()
    #
    # if request.auth.is_superuser:
    #     obj_kdp_account = KDPAccount.objects.filter(pk=account_id).first()
    # else:
    #     obj_kdp_account = KDPAccount.objects.filter(
    #         Q(pk=account_id) & (Q(user=request.auth) | Q(browser__assigned_users=request.auth))).first()

    if obj_kdp_account:
        return obj_kdp_account
    else:
        return 404, 'Not Found KDP Account'


@router.post('/accounts/update/{account_id}', response={200: ModelKDPAccountSchemaOUT, 404: dict})
@public_router.post('/accounts/update/{account_id}', response=ModelKDPAccountSchemaOUT)
def update_account(request, account_id, item: KDPAccountSchemaUpdate):
    obj_kdp_account = KDPAccount.objects.filter(id=account_id).first()
    list_value_old = {}
    if obj_kdp_account:
        if item.username and obj_kdp_account.username != item.username:
            list_value_old['change_username'] = [obj_kdp_account.username, item.username]
            obj_kdp_account.username = item.username
        if item.password and obj_kdp_account.password != item.password:
            list_value_old['change_password'] = [obj_kdp_account.password, item.password]
            obj_kdp_account.password = item.password
        if item.download_sale_version is not None:
            obj_kdp_account.download_sale_version = item.download_sale_version
        if item.auto_version is not None:
            obj_kdp_account.auto_version = item.auto_version
        if item.note:
            obj_kdp_account.note = item.note
        if item.amazon_id:
            obj_kdp_account.amazon_id = item.amazon_id
        if item.full_name:
            obj_kdp_account.full_name = item.full_name
        if item.bank_country:
            obj_kdp_account.bank_country = item.bank_country
        if item.bank_ending:
            obj_kdp_account.bank_ending = item.bank_ending
        if item.status:
            if obj_kdp_account.status != item.status:
                KDPAccountHistory.objects.create(
                    edited_by=request.auth,
                    action="update",
                    account_kdp=f"{obj_kdp_account.id}-{obj_kdp_account.username}",
                    type="change_status",
                    value_old=obj_kdp_account.status,
                    value_new=item.status,
                )
            obj_kdp_account.status = item.status
        if item.bank_number and obj_kdp_account.bank_number != item.bank_number:
            list_value_old['change_banknumber'] = [obj_kdp_account.bank_number, item.bank_number]
            obj_kdp_account.bank_number = item.bank_number
        if item.google_2fa and obj_kdp_account.google_2fa != item.google_2fa:
            list_value_old['change_2fa'] = [obj_kdp_account.google_2fa, item.google_2fa]
            obj_kdp_account.google_2fa = item.google_2fa
        if item.phone and obj_kdp_account.phone != item.phone:
            list_value_old['change_phone'] = [obj_kdp_account.phone, item.phone]
            obj_kdp_account.phone = item.phone
        if item.bod:
            if obj_kdp_account.bod.strftime('%Y-%m-%d') != item.bod:
                list_value_old['change_pod'] = [obj_kdp_account.bod, item.bod]
                obj_kdp_account.bod = item.bod  # YYYY-MM-DD
        if item.daily_date is not None:
            if not obj_kdp_account.daily_date:
                list_value_old['change_daily_date'] = [obj_kdp_account.daily_date, item.daily_date]
                obj_kdp_account.daily_date = item.daily_date
            elif obj_kdp_account.daily_date.strftime('%Y-%m-%d') != item.daily_date:
                list_value_old['change_daily_date'] = [obj_kdp_account.daily_date, item.daily_date]
                obj_kdp_account.daily_date = item.daily_date
        if item.date_die:
            obj_kdp_account.date_die = item.date_die
        if item.country:
            obj_kdp_account.country = item.country
        if item.state:
            obj_kdp_account.state = item.state
        obj_kdp_account.save()
        # Handle create History KDP Account History
        for _type in list_value_old:
            KDPAccountHistory.objects.create(edited_by=request.auth, action='update',
                                             account_kdp=f"{obj_kdp_account.id}-{obj_kdp_account.username}",
                                             type=_type, value_old=list_value_old[_type][0],
                                             value_new=list_value_old[_type][1])
        # Handle Tags
        if item.tags is not None:
            if item.tags:
                list_tag = []
                for tag in item.tags:
                    slug = slugify(tag)
                    if KDPTag.objects.filter(slug=slug).exists():
                        obj_tag = KDPTag.objects.get(slug=slug)
                    else:
                        obj_tag = KDPTag.objects.create(name=tag, slug=slug)
                    list_tag.append(obj_tag)
                obj_kdp_account.tags.set(list_tag)
            else:
                obj_kdp_account.tags.clear()
        # Handle Assign users
        if item.assigned_users is not None:
            all_assign_user = obj_kdp_account.assigned_users.all()
            if item.assigned_users:
                for _assign_user in all_assign_user:
                    if not _assign_user.id in item.assigned_users:
                        obj_kdp_account.assigned_users.remove(_assign_user)
                        KDPAccountHistory.objects.create(edited_by=request.auth, action='delete',
                                                         account_kdp=f"{obj_kdp_account.id}-{obj_kdp_account.username}",
                                                         type='change_assign_user',
                                                         value_old=f'{_assign_user.id}-{_assign_user.username}')

                for user_id in item.assigned_users:
                    obj_assign_user = User.objects.filter(id=user_id).first()
                    if obj_assign_user:
                        check_exists_assign = obj_kdp_account.assigned_users.filter(
                            username=obj_assign_user.username).first()
                        if not check_exists_assign:
                            obj_kdp_account.assigned_users.add(obj_assign_user)
                            KDPAccountHistory.objects.create(edited_by=request.auth, action='update',
                                                             account_kdp=f"{obj_kdp_account.id}-{obj_kdp_account.username}",
                                                             type='change_assign_user',
                                                             value_new=f'{obj_assign_user.id}-{obj_assign_user.username}')
            else:
                obj_kdp_account.assigned_users.clear()
                for _assign_user in all_assign_user:
                    KDPAccountHistory.objects.create(edited_by=request.auth, action='delete',
                                                     account_kdp=f"{obj_kdp_account.id}-{obj_kdp_account.username}",
                                                     type='change_assign_user',
                                                     value_old=f'{_assign_user.id}-{_assign_user.username}')
        obj_kdp_account.save()

        return obj_kdp_account
    else:
        return None
        # return 404, {'message': 'Not found the KDP account'}


@router.post('/accounts/create', response={200: ModelKDPAccountSchemaOUT, 404: str, 500: str, 400: str})
@public_router.post('/accounts/create', response={200: ModelKDPAccountSchemaOUT, 404: str, 500: str, 400: str})
def create_account(request, item: KDPAccountSchemaCreate):
    # obj_browser = FingerBrowser.objects.get(id=item.browser)
    try:
        if item.browser_id:
            obj_exist_kdp = KDPAccount.objects.filter(username=item.username).first()
            if obj_exist_kdp:
                return 400, 'username is exist'

            obj_browser = FingerBrowser.objects.filter(id=item.browser_id).first()
            if obj_browser:
                obj_exist_kdp_acc = KDPAccount.objects.filter(browser=obj_browser).first()
                if not obj_exist_kdp_acc:
                    obj_kdp_account = KDPAccount.objects.create(
                        user=request.auth,
                        username=item.username,
                        password=item.password,
                        download_sale_version=item.download_sale_version,
                        note=item.note,
                        status=item.status,
                        bank_number=item.bank_number,
                        google_2fa=item.google_2fa,
                        phone=item.phone,
                        browser=obj_browser
                    )
                    obj_kdp_account.assigned_users.add(request.auth)
                    if item.tags:
                        for tag in item.tags:
                            slug = slugify(tag)
                            if KDPTag.objects.filter(slug=slug).exists():
                                obj_tag = KDPTag.objects.get(slug=slug)
                            else:
                                obj_tag = KDPTag.objects.create(name=tag, slug=slug)
                            obj_kdp_account.tags.add(obj_tag)
                    return obj_kdp_account

                else:
                    return 404, 'Not Browser'
            else:
                return 404, 'Not Browser'
        else:
            return 400, 'Bad request'
    except Exception as error:
        return 500, str(error)


@router.delete('/accounts/delete/{account_id}')
@public_router.delete('/accounts/delete/{account_id}')
def delete_account(request, account_id):
    if request.auth.is_superuser:
        obj_kdp_account = KDPAccount.objects.filter(id=account_id).first()
        KDPAccountHistory.objects.create(edited_by=request.auth, action='delete',
                                         account_kdp=f"{obj_kdp_account.id}-{obj_kdp_account.username}", )
        obj_kdp_account.delete()
        return {'message': 'Delete completed account KDP'}
    else:
        return {'message': 'Not delete account KDP'}


@public_router.post('/assign_kdps', response={500: dict})
def assign_kdps(request, kdp_ids):
    try:
        list_kdp_ids = [int(kdp_id) for kdp_id in kdp_ids.split("|")]
        print(list_kdp_ids)
        # assign kdp
        for obj_kdp in KDPAccount.objects.filter(id__in=list_kdp_ids):
            obj_user = request.auth
            obj_kdp.assigned_users.add(obj_user)
            obj_kdp.browser.assigned_users.add(obj_user)
        return {"message": "success"}
    except Exception as error:
        return 500, {"message": str(error)}


@router.get('/product/info/{product_id}', response={200: ModelKDPProductSchemaOUT, 404: str})
@public_router.get('/product/info/{product_id}', response={200: ModelKDPProductSchemaOUT, 404: str})
def get_info_product(request, product_id):
    obj_kdp_product = KDPProduct.objects.filter(id=product_id).first()

    if obj_kdp_product:
        return obj_kdp_product
    else:
        return 404, 'Not Found KDP Account'


@router.post("/product/update/{product_id}", response={200: ModelKDPProductSchemaOUT, 404: str, 401: str})
@public_router.post("/product/update/{product_id}", response={200: ModelKDPProductSchemaOUT, 404: str, 401: str})
def update_product(request, product_id, item: KDPProductSchemaUpdate):
    if request.auth.is_superuser:
        obj_kdp_product = KDPProduct.objects.filter(id=product_id).first()
        if obj_kdp_product:
            if item.title:
                obj_kdp_product.title = item.title
            if item.author:
                obj_kdp_product.author = item.author
            if item.asin:
                obj_kdp_product.asin = item.asin
            if item.isbn:
                obj_kdp_product.isbn = item.isbn
            if item.image_url:
                obj_kdp_product.image_url = item.image_url
            if item.tags is None:
                obj_kdp_product.tags.clear()
                if item.tags:
                    for tag in item.tags:
                        slug = slugify(tag)
                        if KDPTag.objects.filter(slug=slug).exists():
                            obj_tag = KDPTag.objects.get(slug=slug)
                        else:
                            obj_tag = KDPTag.objects.create(name=tag, slug=slug)
                        obj_kdp_product.tags.add(obj_tag)
            if item.status:
                obj_kdp_product.status = item.status
            if item.publish_date:
                obj_kdp_product.publish_date = item.publish_date
            obj_kdp_product.save()
            return obj_kdp_product
        else:
            return 404, 'Not found the product '
    else:
        return 401, 'unauthorized'


@router.get('/accounts/otp/{account_id}', response={200: str, 404: str})
@public_router.get('/accounts/otp/{account_id}', response={200: str, 404: str})
def get_otp_account(request, account_id):
    if request.auth.is_superuser:
        obj_kdp_account = KDPAccount.objects.filter(pk=account_id).first()
    else:
        obj_kdp_account = KDPAccount.objects.filter(
            Q(pk=account_id) & Q(assigned_users=request.auth)).first()

    if obj_kdp_account:
        if obj_kdp_account.google_2fa:
            totp = pyotp.TOTP(obj_kdp_account.google_2fa.replace(' ', ''))
            return totp.now()
        else:
            return "000000"
    else:
        return 404, 'Not Found KDP Account'


@router.post('/accounts/update_password/{account_id}', response={200: str, 404: str, 401: str, 400: str})
@public_router.post('/accounts/update_password/{account_id}', response={200: str, 404: str, 401: str, 400: str})
def kdp_account_update_password(request, account_id, item: KDPAccountSchemaUpdatePassword):
    if request.auth.is_superuser:
        obj_kdp_account = KDPAccount.objects.filter(id=account_id).first()
        if obj_kdp_account:
            if obj_kdp_account.password == item.old_password and obj_kdp_account.password != item.new_password:
                _tag = "changed password"
                if obj_tag := KDPTag.objects.filter(name=_tag).first():
                    pass
                else:
                    obj_tag = KDPTag.objects.create(name=_tag, slug=slugify(_tag))
                obj_kdp_account.tags.add(obj_tag)
                obj_kdp_account.password = item.new_password
                obj_kdp_account.save()
                KDPAccountHistory.objects.create(edited_by=request.auth, action='update',
                                                 account_kdp=f"{obj_kdp_account.id}-{obj_kdp_account.username}",
                                                 type='change_password', value_old=item.old_password,
                                                 value_new=item.new_password)
                return 'success'
            else:
                return 400, 'bad request'
        else:
            return 404, 'not found'
    else:
        return 401, 'unauthorized'


@router.post('/accounts/update_2fa/{account_id}', response={200: str, 404: str, 401: str, 400: str})
@public_router.post('/accounts/update_2fa/{account_id}', response={200: str, 404: str, 401: str, 400: str})
def kdp_account_update_2fa(request, account_id, item: KDPAccountSchemaUpdate2FA):
    if request.auth.is_superuser:
        obj_kdp_account = KDPAccount.objects.filter(id=account_id).first()
        if obj_kdp_account:
            if obj_kdp_account.google_2fa == item.old_2fa and obj_kdp_account.google_2fa != item.new_2fa:
                _tag = "changed 2fa"
                if obj_tag := KDPTag.objects.filter(name=_tag).first():
                    pass
                else:
                    obj_tag = KDPTag.objects.create(name=_tag, slug=slugify(_tag))
                obj_kdp_account.tags.add(obj_tag)
                obj_kdp_account.google_2fa = item.new_2fa
                obj_kdp_account.save()
                KDPAccountHistory.objects.create(edited_by=request.auth, action='update',
                                                 account_kdp=f"{obj_kdp_account.id}-{obj_kdp_account.username}",
                                                 type='change_2fa', value_old=item.old_2fa,
                                                 value_new=item.new_2fa)
                return 200, 'success'
            return 400, 'bad request'
        else:
            return 404, 'not found'
    else:
        return 401, 'unauthorized'


@router.get('/list_team', response={200: List[ModelKDPTeamSchemaOUT], 401: str})
@public_router.get('/list_team', response={200: List[ModelKDPTeamSchemaOUT], 401: str})
def list_team(request):
    if request.auth.is_superuser or request.auth.role == 'leader':
        obj_team = KDPTeam.objects.all()
        return obj_team
    else:
        return 401, 'unauthorized'


@router.get('/download_sale', response=KdpDownloadSaleOut)
@public_router.get('/download_sale', response=KdpDownloadSaleOut)
@paginate(CustomPageNumberPagination)
def list_download_sale(request, filters: KDPDownloadAPIFilters = Query(...), order_by: str = "id",
                       direction: str = "desc",
                       **kwargs):
    if request.auth.is_superuser:
        _query = KDPDownloadSale.objects.all()

        if direction == "asc":
            _direction = ""
        else:
            _direction = "-"

        if order_by:
            _query = _query.order_by(f"{_direction}{order_by}")
        if filters.by_ids:
            list_ids = [int(_id.strip()) for _id in filters.by_ids]
            if list_ids:
                _query = _query.filter(pk__in=list_ids)
        if filters.team:
            _query = _query.filter(kdp_account__team__name__contains=filters.team.strip())
        return _query
    else:
        return {'message': 'unauthorized'}


@router.get('/product', response=KDPProductSchemaOUT)
@public_router.get('/product', response=KDPProductSchemaOUT)
@paginate(CustomPageNumberPagination)
def list_product(request, filters: KDPProductAPIFilters = Query(...), order_by: str = "id", direction: str = "desc",
                 **kwargs):
    if request.auth.is_superuser:
        _query = KDPProduct.objects.all()

        if direction == "asc":
            _direction = ""
        else:
            _direction = "-"

        if order_by:
            _query = _query.order_by(f"{_direction}{order_by}")
        if filters.by_ids:
            list_ids = [int(_id.strip()) for _id in filters.by_ids]
            if list_ids:
                _query = _query.filter(pk__in=list_ids)
        if filters.team:
            _query = _query.filter(kdp_account__team__name__contains=filters.team.strip())
        if filters.title:
            _query = _query.filter(title__icontains=filters.title)
        if filters.author:
            _query = _query.filter(author__icontains=filters.author)
        if filters.asin:
            _query = _query.filter(asin__icontains=filters.asin)
        if filters.isbn:
            _query = _query.filter(isbn__icontains=filters.isbn)
        if filters.image_url:
            _query = _query.filter(image_url__icontains=filters.image_url)
        if filters.publish_date:
            if filters.publish_date == 'none':
                _query = _query.filter(publish_date__isnull=True)
            else:
                _query = _query.filter(publish_date__icontains=filters.publish_date)
        if filters.status:
            _query = _query.filter(status__icontains=filters.status)
        return _query
    else:
        return {'message': 'unauthorized'}


@router.post("/product_publish")
@public_router.post("/product_publish")
def upload_product_publish(request, account_id, xfiles: List[UploadedFile] = File(...)):
    if account_id:
        obj_kdp_user = KDPAccount.objects.filter(id=account_id).first()
        if obj_kdp_user:
            for file in xfiles:
                print(file.name, file.content_type)
                try:
                    publish_csv = file
                    publish_csv_name = file.name

                    obj_publish = KDPDownloadProductPublish.objects.create(
                        kdp_account=obj_kdp_user,
                        publish_csv=publish_csv,
                        publish_csv_name=publish_csv_name,
                    )
                    print(obj_publish)
                except:
                    print(traceback.print_exc())

        return {'message': 'success'}
    else:
        return HttpResponse("Invalid input", status_code=422)


@router.get('/products_publish', response=KDPProductPublishSchemaOUT)
@public_router.get('/products_publish', response=KDPProductPublishSchemaOUT)
@paginate(CustomPageNumberPagination)
def list_product_publish(request, filters: KDPProductPublishAPIFilters = Query(...), order_by: str = "id",
                         direction: str = "desc",
                         **kwargs):
    if request.auth.is_superuser:
        _query = KDPProductPublish.objects.all()

        if direction == "asc":
            _direction = ""
        else:
            _direction = "-"

        if order_by:
            _query = _query.order_by(f"{_direction}{order_by}")
        if filters.by_ids:
            list_ids = [int(_id.strip()) for _id in filters.by_ids]
            if list_ids:
                _query = _query.filter(pk__in=list_ids)
        if filters.team:
            _query = _query.filter(kdp_account__team__name__contains=filters.team.strip())
        if filters.title:
            _query = _query.filter(title__icontains=filters.title)
        if filters.author:
            _query = _query.filter(author__icontains=filters.author)
        if filters.asin:
            _query = _query.filter(asin__icontains=filters.asin)
        if filters.isbn:
            _query = _query.filter(isbn__icontains=filters.isbn)
        if filters.last_edit_date:
            if filters.last_edit_date == 'none':
                _query = _query.filter(last_edit_date__isnull=True)
            else:
                _query = _query.filter(last_edit_date__icontains=filters.last_edit_date)
        if filters.release_date:
            if filters.release_date == 'none':
                _query = _query.filter(release_date__isnull=True)
            else:
                _query = _query.filter(release_date__icontains=filters.release_date)
        if filters.status:
            _query = _query.filter(status__icontains=filters.status)
        if filters.format_book:
            _query = _query.filter(format_book__icontains=filters.format_book)
        if filters.price:
            _query = _query.filter(price__icontains=filters.price)
        if filters.currency:
            _query.filter(currency__icontains=filters.currency)

        return _query
    else:
        return {'message': 'unauthorized'}


@router.post("/product_publish/update/{product_id}",
             response={200: ModelKDPProductPublishSchemaOUT, 404: str, 401: str})
@public_router.post("/product_publish/update/{product_id}",
                    response={200: ModelKDPProductPublishSchemaOUT, 404: str, 401: str})
def update_product_publish(request, product_id: int, item: KDPProductPublishSchemaUpdate):
    if request.auth.is_superuser:
        obj_kdp_product = KDPProductPublish.objects.filter(id=product_id).first()
        if obj_kdp_product:
            if item.title:
                obj_kdp_product.title = item.title
            if item.author:
                obj_kdp_product.author = item.author
            if item.amazon_product_id:
                obj_kdp_product.amazon_product_id = item.amazon_product_id
            if item.asin:
                obj_kdp_product.asin = item.asin
            if item.isbn:
                obj_kdp_product.isbn = item.isbn
            if item.image_url:
                obj_kdp_product.image_url = item.image_url
            if item.status:
                obj_kdp_product.status = item.status
            if item.format_book:
                obj_kdp_product.format_book = item.format_book
            if item.price:
                obj_kdp_product.price = item.price
            if item.currency:
                obj_kdp_product.currency = item.currency
            if item.trademark_level:
                obj_kdp_product.trademark_level = item.trademark_level
            if item.idea:
                obj_kdp_product.idea = item.idea
            if item.last_edit_date:
                obj_kdp_product.last_edit_date = item.last_edit_date  # YYYY-MM-DD
            if item.release_date:
                obj_kdp_product.release_date = item.release_date  # YYYY-MM-DD
            if item.kdp_account_id:
                accounts = KDPAccount.objects.filter(pk=item.kdp_account_id)
                if accounts.exists():
                    obj_kdp_product.kdp_account = accounts.first()
            obj_kdp_product.save()
            return obj_kdp_product
        else:
            return 404, 'Product Not Found'
    else:
        return 401, 'unauthorized'


@router.post("/analyze_sale_json", response={200: str, 401: str})
@public_router.post("/analyze_sale_json", response={200: str, 401: str})
def analyze_sale_json(request):
    if request.auth.is_superuser:
        if realtime_db.child('read_json_sale').get() == True:
            return 200, 'busy'
        
        if settings.DEBUG:
            read_json_sale()
        else:
            read_json_sale.delay()
        return 200, 'successful'
    else:
        return 401, 'unauthorized'


@router.post("/analyze_product_json", response={200: str, 401: str})
@public_router.post("/analyze_product_json", response={200: str, 401: str})
def analyze_product_json(request):
    if request.auth.is_superuser:
        if settings.DEBUG:
            read_json_product()
        else:
            read_json_product.delay()
        return 200, 'successful'
    else:
        return 401, 'unauthorized'


@router.post("/handle_charts_and_reports", response={200: str, 401: str})
@public_router.post("/handle_charts_and_reports", response={200: str, 401: str})
def handle_charts_and_reports(request):
    if request.auth.is_superuser:    
        if settings.DEBUG:
            handle_charts_and_reports()
        else:
            handle_charts_and_reports.delay()
        return 200, 'successful'
    else:
        return 401, 'unauthorized'


@router.post("/bulk_auto_version", response={200: str, 401: str, 404: str})
@public_router.post("/bulk_auto_version", response={200: str, 401: str, 404: str})
def bulk_auto_version(request, list_username: str, auto_version: int = None, download_sale_version: int = None):
    if request.auth.is_superuser:
        list_username = list_username.split(',')
        list_acc = KDPAccount.objects.filter(username__in=list_username)
        if list_acc:
            if auto_version is not None:
                list_acc.update(auto_version=auto_version)
            if download_sale_version is not None:
                list_acc.update(download_sale_version=download_sale_version)
        else:
            return 404, 'Not found the Account KDP'
        return 200, 'successful'
    else:
        return 401, 'unauthorized'


@router.get("/team", response={200: str, 404: str})
@public_router.get("/team", response={200: str, 404: str})
def get_team(request, username: str):
    if username:
        obj_team = KDPTeam.objects.filter(Q(assigned_users__username=username) | Q(leader__username=username)).first()
        if obj_team:
            name = obj_team.name
            return 200, name
        return 404, 'Not found the Team'
    return 404, 'Not username'


@router.post("/automation/log/{kdp_account_id}")
@public_router.post("/automation/log/{kdp_account_id}")
def automation_log(request, kdp_account_id, log: KDPDownloadLogSchema):
    obj_kdp_account = KDPAccount.objects.filter(id=kdp_account_id).first()
    if obj_kdp_account:
        if log.log:
            KDPDownloadSaleLog.objects.create(
                kdp_account=obj_kdp_account,
                log=log.log,
                type=log.type
            )
            # msg = f"[{log.type}] - {kdp_account_id}:{obj_kdp_account.username}: {log.log}"

            if "account terminate" in log.log.lower():
                if not obj_kdp_account.status == 'active':
                    if not obj_kdp_account.date_die:
                        obj_kdp_account.date_die = datetime.datetime.now()
                else:
                    obj_kdp_account.date_die = datetime.datetime.now()

                obj_kdp_account.status = "terminated"
                obj_kdp_account.save()
                # send notification telegram
                # msg = f"[{log.type}] - {obj_kdp_account.username}: {log.log}"
            elif "account locked" in log.log.lower():
                if not obj_kdp_account.status == 'active':
                    if not obj_kdp_account.date_die:
                        obj_kdp_account.date_die = datetime.datetime.now()
                else:
                    obj_kdp_account.date_die = datetime.datetime.now()

                obj_kdp_account.status = "locked"
                obj_kdp_account.save()
                # send notification telegram
                # msg = f"[{log.type}] - {obj_kdp_account.username}: {log.log}"
            elif "account closed" in log.log.lower():
                if not obj_kdp_account.status == 'active':
                    if not obj_kdp_account.date_die:
                        obj_kdp_account.date_die = datetime.datetime.now()
                else:
                    obj_kdp_account.date_die = datetime.datetime.now()

                if "can not download" in log.log.lower():
                    obj_kdp_account.status = "terminated"
                else:
                    obj_kdp_account.status = "closed"
                obj_kdp_account.save()
                # send notification telegram
                # msg = f"[{log.type}] - {obj_kdp_account.username}: {log.log}"
            elif "account verify bank" in log.log.lower():
                obj_kdp_account.save()
                # send notification telegram
                # msg = f"[{log.type}] - {obj_kdp_account.username}: {log.log}"

            return {"message": "success"}
    else:
        return HttpError(404, "Not Found KDP Account")


@router.post("/product/json")
@public_router.post("/product/json")
def automation_upload_product(request, account_id: str, data: AutomationProductSchemaUpdate):
    if account_id:
        obj_kdp_user = KDPAccount.objects.filter(id=account_id).first()
        if obj_kdp_user:
            obj_publish = KDPDownloadProductPublish.objects.create(
                kdp_account=obj_kdp_user,
                publish_json=data.product,
                publish_json_name=f"{datetime.datetime.now()}.json",
            )
        return {'message': 'success'}
    else:
        return HttpResponse("Invalid input", status_code=422)


@router.post("/sale/json")
@public_router.post("/sale/json")
def automation_upload_sale(request, account_id: str, data: AutomationSaleSchemaUpdate):
    if account_id:
        obj_kdp_user = KDPAccount.objects.filter(id=account_id).first()
        if obj_kdp_user:
            data_sale = ''
            data_payment = ''
            if data.sale:
                data_sale = json.loads(data.sale)
            if data.payment:
                data_payment = json.loads(data.payment)
            obj_publish = KDPDownloadSale.objects.create(
                kdp_account=obj_kdp_user,
                sale_json=data_sale,
                sale_json_name=f"Sale-{datetime.datetime.now().date()}.json",
                payment_json=data_payment,
                payment_json_name=f"Payment-{datetime.datetime.now().date()}.json",
            )
        return {'message': 'success'}
    else:
        return HttpResponse("Invalid input", status_code=422)


@router.post("/download_sale/update_status")
@public_router.post("/download_sale/update_status")
def download_sale_update_status(request, account_id: str, type: str):
    try:
        if request.auth.is_superuser:
            if type == "csv":
                KDPDownloadSale.objects.filter(kdp_account__id=account_id, sale_csv__isnull=False).update(status='pending')
            elif type == "json":
                KDPDownloadSale.objects.filter(kdp_account__id=account_id, sale_json__isnull=False).update(
                    status='pending')
            return {"message": "success"}
        else:
            return HttpResponse("Invalid input", status_code=422)
    except Exception as exc:
        return {"message": f"{exc}"}


@router.post("/check_pending_records")
@public_router.post("/check_pending_records")
def check_pending_records(request):
    if request.auth.is_superuser:    
        if settings.DEBUG:
            check_pending_records_task()
        else:
            check_pending_records_task.delay()
        return 200, 'successful'
    else:
        return 401, 'unauthorized'


@router.get("/accounts/info/lite/{account_id}/", response={200: AccountLiteOut, 404: ErrorResponse})
@public_router.get("/accounts/info/lite/{account_id}/", response={200: AccountLiteOut, 404: ErrorResponse})
def get_info_account_lite(request, account_id: int):
    if request.auth.is_superuser:
        account = KDPAccount.objects.filter(pk=account_id).first()
    else:
        account = KDPAccount.objects.filter(
            Q(pk=account_id) & (Q(user=request.auth) | Q(browser__assigned_users=request.auth))
        ).first()
    
    if account:
        return 200, AccountLiteOut(
            id=account.id,
            username=account.username,
            password=account.password
        )
    else:
        return 404, ErrorResponse(message="Account not found")
