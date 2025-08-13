from ninja import Schema, ModelSchema, Field
from .models import FingerBrowser, BrowserTag
from users.schema import UserProfileSchema
from typing import List, Any
from ninja.pagination import PaginationBase


class CustomPageNumberPagination(PaginationBase):
    class Input(Schema):
        page: int = Field(1, gt=0)
        per_page: int = Field(50, gt=0)

    class Output(Schema):
        items: List[Any]
        total: int
        per_page: int

    def paginate_queryset(self, queryset, request, **params):
        page: int = params["pagination"].page  # type: ignore
        per_page: int = params["pagination"].per_page
        offset = (page - 1) * per_page
        return {
            "items": list(queryset[offset: offset + per_page]),
            "total": queryset.count(),
            "per_page": per_page
        }


class BrowserTagSchema(ModelSchema):
    class Config:
        model = BrowserTag
        model_fields = ["name", "slug"]


class ModelFingerBrowserSchema(ModelSchema):
    tags: List[BrowserTagSchema] = None
    user: UserProfileSchema

    class Config:
        model = FingerBrowser
        model_fields = ['id', 'user', 'firebase_id', 'browser_type', 'proxy_type', 'proxy_ip', 'proxy_port',
                        'proxy_user', 'proxy_pass', 'profile_name', 'tags', 'note', 'finger_info', 'user']


class ModelFingerBrowserSchemaOUT(ModelSchema):
    tags: List[BrowserTagSchema] = None
    user: UserProfileSchema

    class Config:
        model = FingerBrowser
        model_fields = ['id', 'user', 'firebase_id', 'proxy_type', 'proxy_ip', 'proxy_port', 'proxy_user', 'proxy_pass',
                        'profile_name', 'browser_type', 'finger_info', 'assigned_users', 'tags', 'webgl', 'note']


class BrowsersSchemaOut(Schema):
    items: List[ModelFingerBrowserSchemaOUT]
    total: int
    per_page: int


class FingerBrowserAPIFilters(Schema):
    id: str = None
    user: int = None
    firebase_id: str = None
    proxy_type: str = None
    proxy_ip: str = None
    proxy_port: str = None
    proxy_user: str = None
    profile_name: str = None
    browser_type: str = None
    assigned_users: str = None
    tags: str = None
    webgl: str = None
    note: str = None
    by_ids: list = None
    by_firebases: list = None
    by_profiles: list = None


class FingerBrowserSchemaCreate(Schema):
    proxy_type: str = None
    proxy_ip: str = None
    proxy_port: str = None
    proxy_user: str = None
    proxy_pass: str = None
    profile_name: str = None
    browser_type: str = None
    assigned_users: list = None
    tags: list = None
    note: str = None
    

class FingerBrowserSchemaUpdate(Schema):
    proxy_type: str = None
    proxy_ip: str = None
    proxy_port: str = None
    proxy_user: str = None
    proxy_pass: str = None
    profile_name: str = None
    browser_type: str = None
    assigned_users: list = None
    tags: list = None
    note: str = None
    finger_info: Any = None
