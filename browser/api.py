import uuid

from kdp.models import KDPAccount, KDPAccountHistory
from ninja import Router, Query
from ninja.pagination import paginate
from slugify import slugify

from .models import FingerBrowser, BrowserTag
from .schema import (
    ModelFingerBrowserSchemaOUT,
    FingerBrowserSchemaUpdate,
    FingerBrowserAPIFilters,
    FingerBrowserSchemaCreate,
    BrowsersSchemaOut,
    CustomPageNumberPagination
)
from .utils.fake_browser import create_fake_finger
from users.models import User

router = Router()
public_router = Router()


# Get all finger by user
@router.get('/get_all', response=BrowsersSchemaOut)
@public_router.get('/get_all', response=BrowsersSchemaOut)
@paginate(CustomPageNumberPagination)
def get_all_finger_by_user(request, filters: FingerBrowserAPIFilters = Query(...), order_by: str = "id",
                           direction: str = "desc", **kwargs):
    if request.auth.is_superuser:
        _query = FingerBrowser.objects.select_related('user').prefetch_related('assigned_users', 'tags').all()
    else:
        _query = FingerBrowser.objects.select_related('user').prefetch_related('assigned_users', 'tags').filter(assigned_users=request.auth)

    if direction == "asc":
        _direction = ""
    else:
        _direction = "-"

    if order_by:
        print("sort_by", _direction, order_by)
        _query = _query.order_by(f"{_direction}{order_by}")

    if filters.by_ids:
        list_id = [int(_id.strip()) for _id in filters.by_ids]
        if list_id:
            _query = _query.filter(pk__in=list_id)
    if filters.by_firebases:
        list_firebase = [_firebase.strip() for _firebase in filters.by_firebases]
        if list_firebase:
            _query = _query.filter(firebase_id__in=list_firebase)
    if filters.by_profiles:
        list_profile = [_profiles.strip() for _profiles in filters.by_profiles]
        if list_profile:
            _query = _query.filter(profile_name__in=list_profile)
    if filters.id:
        _query = _query.filter(id=filters.id)
    if filters.user:
        _query = _query.filter(user=filters.user)
    if filters.firebase_id:
        _query = _query.filter(firebase_id=filters.firebase_id)
    if filters.proxy_type:
        _query = _query.filter(proxy_type=filters.proxy_type)
    if filters.proxy_ip:
        _query = _query.filter(proxy_ip__icontains=filters.proxy_ip)
    if filters.proxy_port:
        _query = _query.filter(proxy_port=filters.proxy_port)
    if filters.proxy_user:
        _query = _query.filter(proxy_user=filters.proxy_user)
    if filters.profile_name:
        _query = _query.filter(profile_name__icontains=filters.profile_name)
    if filters.browser_type:
        _query = _query.filter(browser_type=filters.browser_type)
    if filters.assigned_users:
        _query = _query.filter(assigned_users=filters.assigned_users)
    if filters.tags:
        for tag in filters.tags.split(","):
            _query = _query.filter(tags__name=tag)
    if filters.note:
        _query = _query.filter(note__icontains=filters.note)
    if filters.webgl:
        _query = _query.filter(webgl__icontains=filters.webgl)

    return _query


# Get meta finger browser
@router.get('/get_info/{browser_id}', response=ModelFingerBrowserSchemaOUT)
@public_router.get('/get_info/{browser_id}', response=ModelFingerBrowserSchemaOUT)
def get_info_finger_by_id(request, browser_id):
    obj_finger = FingerBrowser.objects.filter(id=browser_id).first()
    # if request.auth.is_superuser:
    #     obj_finger = FingerBrowser.objects.filter(id=browser_id).first()
    # else:
    #     obj_finger = FingerBrowser.objects.filter(id=browser_id, user=request.auth).first()
    return obj_finger


# Update meta finger
@router.post("/update/{browser_id}", response={200: ModelFingerBrowserSchemaOUT, 404: str})
@public_router.post("/update/{browser_id}", response={200: ModelFingerBrowserSchemaOUT, 404: str})
def update(request, browser_id, item: FingerBrowserSchemaUpdate):
    finger = FingerBrowser.objects.filter(id=browser_id).first()
    if finger:
        if item.proxy_type:
            finger.proxy_type = item.proxy_type
        if item.proxy_ip:
            old_proxy_ip = finger.proxy_ip
            finger.proxy_ip = item.proxy_ip
        if item.proxy_port:
            finger.proxy_port = item.proxy_port
        if item.proxy_user:
            finger.proxy_user = item.proxy_user
        if item.proxy_pass:
            finger.proxy_pass = item.proxy_pass
        if item.profile_name:
            finger.profile_name = item.profile_name
        if item.browser_type:
            finger.browser_type = item.browser_type
        if item.note:
            finger.note = item.note
        if item.finger_info:
            finger.finger_info = item.finger_info
        # handle Tags
        if item.tags is not None:
            if item.tags:
                list_tags = []
                for tag in item.tags:
                    if BrowserTag.objects.filter(name=tag).exists():
                        obj_tag = BrowserTag.objects.get(name=tag)
                    else:
                        slug = slugify(tag)
                        obj_tag = BrowserTag.objects.create(name=tag, slug=slug)
                    list_tags.append(obj_tag)
                finger.tags.set(list_tags)
            else:
                finger.tags.clear()
        # handle Assign
        if item.assigned_users is not None:
            if item.assigned_users:
                list_assign_user = []
                for user_id in item.assigned_users:
                    assign_user = User.objects.filter(id=user_id).first()
                    list_assign_user.append(assign_user)
                finger.assigned_users.set(list_assign_user)
            else:
                finger.assigned_users.clear()
        finger.save()
        # handle History change proxy_ip if account KDP exists
        if item.proxy_ip and not item.proxy_ip == old_proxy_ip:
            if KDPAccount.objects.filter(browser=finger).exists():
                obj_account_kdp = KDPAccount.objects.filter(browser=finger).first()
                KDPAccountHistory.objects.create(edited_by=request.auth, action='update',
                                                 account_kdp=f"{obj_account_kdp.id}-{obj_account_kdp.username}",
                                                 type='change_proxy', value_old=old_proxy_ip,
                                                 value_new=item.proxy_ip)
        return finger
    else:
        return 404, {'message': 'Not found the browser '}


@router.post("/new_browser", response={200: ModelFingerBrowserSchemaOUT, 404: str})
@public_router.post("/new_browser", response={200: ModelFingerBrowserSchemaOUT, 404: str})
def create_browser(request, item: FingerBrowserSchemaCreate):
    try:
        finger_info = create_fake_finger()
        firebase_id = str(uuid.uuid4().hex)

        obj_finger = FingerBrowser.objects.create(
            user=request.auth,
            firebase_id=firebase_id,
            proxy_type=item.proxy_type,
            proxy_ip=item.proxy_ip,
            proxy_port=item.proxy_port,
            proxy_user=item.proxy_user,
            proxy_pass=item.proxy_pass,
            profile_name=item.profile_name,
            browser_type=item.browser_type,
            finger_info=finger_info,
            webgl=finger_info.get("DanaFP.webgl.GPU"),
            note=item.note
        )
        obj_finger.assigned_users.add(request.auth)
    except:
        return 404, {"message": "Bad request"}

    if item.tags:
        for tag in item.tags:
            slug = slugify(tag)
            if BrowserTag.objects.filter(slug=slug).exists():
                obj_tag = BrowserTag.objects.get(slug=slug)
            else:
                obj_tag = BrowserTag.objects.create(name=tag, slug=slug)
            obj_finger.tags.add(obj_tag)
    return obj_finger


@router.delete('/delete/{browser_id}')
@public_router.delete('/delete/{browser_id}')
def delete_browser(request, browser_id):
    finger = FingerBrowser.objects.filter(id=browser_id)
    if finger:
        finger.delete()
        return {"message": "delete completed"}
    else:
        return 404, {"message": "Bad request"}


@public_router.post('/assign_browsers')
def assign_browser(request, browser_ids):
    try:
        list_browser_ids = [int(browser_id) for browser_id in browser_ids.split("|")]
        for obj_browser in FingerBrowser.objects.filter(id__in=list_browser_ids):
            obj_user = request.auth
            obj_browser.assigned_users.add(obj_user)
        return {"message": "success"}
    except Exception as error:
        return 500, {"message": str(error)}
