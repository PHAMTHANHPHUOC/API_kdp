from ninja import Router, File, Form
from django.contrib.auth import get_user_model
from typing import List

from .models import ExternalIP
from .schema import UserProfileSchema, UpdateUserProfileSchema
from ninja.files import UploadedFile

User = get_user_model()
router = Router()
public_router = Router()


@router.get('/login', response={200: dict, 401: str})
@public_router.get('/login', response={200: dict, 401: str})
def basic(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')

    if request.auth.is_superuser:
        return 200, {"username": request.auth.username, "role": "super_user", "ip": ip}
    else:
        external_ip = ExternalIP.objects.filter(mac__icontains=ip).first()
        if external_ip:
            return {"username": request.auth.username, "role": request.auth.role, "ip": ip}
        else:
            return 401, f"Unauthorized - {ip}"


@router.get('/list', response=List[UserProfileSchema])
@public_router.get('/list', response=List[UserProfileSchema])
def list_user(request):
    return User.objects.filter(is_active=True)


@router.get('/list_leader', response=List[UserProfileSchema])
@public_router.get('/list_leader', response=List[UserProfileSchema])
def list_user_leader(request):
    return User.objects.filter(is_active=True, role='leader')


@router.post("/update_user")
@public_router.post("/update_user")
def update_user(request, image: UploadedFile = File(None), firstname: str = None, lastname: str = None,
                bod: str = None):
    obj_user = request.auth
    if obj_user:
        is_update = False
        if image is not None:
            obj_user.image = image
            is_update = True
        if bod is not None and bod:
            obj_user.bod = bod
            is_update = True
        if firstname is not None and firstname:
            obj_user.first_name = firstname
            is_update = True
        if lastname is not None and lastname:
            obj_user.last_name = lastname
            is_update = True
        if is_update:
            obj_user.save()
            return {"message": "success"}
        return {"message": "Not Update "}
    return {"message": "Not Found User"}
