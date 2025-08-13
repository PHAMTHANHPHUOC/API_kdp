from datetime import datetime
from ninja import Schema, ModelSchema
from browser.schema import ModelFingerBrowserSchema
from .models import KDPAccount, KDPProduct, KDPTag, KDPTeam, KDPDownloadSale, KDPProductPublish
from users.schema import UserProfileSchema
from typing import Any, List


class KDPAccountIn(Schema):
    pass


class ModelKDPDownloadSaleSchemaOUT(ModelSchema):
    class Config:
        model = KDPDownloadSale
        model_fields = ['id', 'sale_csv', 'payment_csv']


class KDPDownloadLogSchema(Schema):
    type: str = "unknown"
    log: str


class ModelKDPTagSchema(ModelSchema):
    class Config:
        model = KDPTag
        model_fields = ["name", "slug"]


class ModelKDPTeamSchemaOUT(ModelSchema):
    class Config:
        model = KDPTeam
        model_fields = ["id", "name", "code"]


class ModelKDPUploadSaleOUT(Schema):
    created_at: datetime


class ModelKDPAccountSchemaOUT(ModelSchema):
    browser: ModelFingerBrowserSchema = None
    user: UserProfileSchema = None
    tags: List[ModelKDPTagSchema] = None
    team: ModelKDPTeamSchemaOUT = None
    latest_download_sale: ModelKDPUploadSaleOUT = None

    class Config:
        model = KDPAccount
        model_fields = [
            "id",
            "username",
            "password",
            "browser",
            "google_2fa",
            "download_sale_version",
            "auto_version",
            "user",
            "status",
            "tags",
            "note",
            "bank_number",
            "assigned_users",
            "phone",
            "bod",
            "amazon_id",
            "bank_country",
            "bank_ending",
            "full_name",
            "team",
            "daily_date",
            "date_die",
            "country",
            "state",
            "gpm_finger_info",
            "tnm_finger_info",
        ]

    @staticmethod
    def resolve_latest_download_sale(obj):
        latest_sale = obj.latest_download_sale
        if latest_sale:
            return ModelKDPUploadSaleOUT(created_at=latest_sale.created_at)
        return None


class KdpAccountsSchemaOut(Schema):
    items: List[ModelKDPAccountSchemaOUT]
    total: int
    per_page: int


class KDPAccountSchemaUpdate(Schema):
    username: str = None
    password: str = None
    browser_id: int = None
    google_2fa: str = None
    download_sale_version: int = None
    auto_version: int = None
    status: str = None
    note: str = None
    bank_number: str = None
    phone: str = None
    bod: str = None
    assigned_users: list = None
    tags: list = None
    amazon_id: str = None
    full_name: str = None
    bank_country: str = None
    bank_ending: str = None
    daily_date: str = None
    date_die: str = None
    country: str = None
    state: str = None

class KDPAccountSchemaCreate(Schema):
    username: str = None
    password: str = None
    browser_id: int = None
    google_2fa: str = None
    download_sale_version: int = 0
    status: str = None
    note: str = None
    bank_number: str = None
    phone: str = None
    bod: str = None
    tags: list = None
    amazon_id: list = None
    full_name: str = None
    bank_country: str = None
    bank_ending: str = None


class KDPAccountAPIFilters(Schema):
    id: int = None
    username: str = None
    browser_id: int = None
    firebase_id: str = None
    google_2fa: str = None
    download_sale_version: int = None
    auto_version: int = None
    status: str = None
    tags: str = None
    note: str = None
    bank_number: str = None
    phone: str = None
    bod: str = None
    by_ids: list = None
    by_usernames: list = None
    amazon_id: str = None
    full_name: str = None
    bank_country: str = None
    bank_ending: str = None
    proxy_ip: str = None
    proxy_port: str = None
    daily_date: str = None


class ModelKDPProductSchemaOUT(ModelSchema):
    tags: List[ModelKDPTagSchema] = None

    class Config:
        model = KDPProduct
        model_fields = ['id', 'title', 'author', 'asin', 'isbn', 'image_url', 'kdp_account', 'tags', 'publish_date', 'status']


class KDPProductSchemaOUT(Schema):
    items: List[ModelKDPProductSchemaOUT]
    total: int
    per_page: int


class KDPProductAPIFilters(Schema):
    id: int = None
    title: str = None
    author: str = None
    asin: str = None
    isbn: str = None
    image_url: str = None
    publish_date: str = None
    status: str = None
    by_ids: list = None
    team: str = None


class KDPProductSchemaUpdate(Schema):
    title: str = None
    author: str = None
    asin: str = None
    isbn: str = None
    image_url: str = None
    kdp_account: int = None
    tags: list = None
    publish_date: str = None
    status: str = None


class KDPAccountSchemaUpdatePassword(Schema):
    old_password: str
    new_password: str


class KDPAccountSchemaUpdate2FA(Schema):
    old_2fa: str
    new_2fa: str


class KdpDownloadSaleOut(Schema):
    items: List[ModelKDPDownloadSaleSchemaOUT]
    total: int
    per_page: int


class KDPDownloadAPIFilters(Schema):
    by_ids: int = None
    team: str = None


class ModelKDPProductPublishSchemaOUT(ModelSchema):
    tags: List[ModelKDPTagSchema] = None

    class Config:
        model = KDPProductPublish
        model_fields = ['id', 'amazon_product_id', 'title', 'author', 'asin', 'isbn', 'image_url', 'kdp_account', 'tags',
                        'last_edit_date', 'release_date', 'format_book', 'price', 'currency', 'book_type', 'status', ]


class KDPProductPublishSchemaOUT(Schema):
    items: List[ModelKDPProductPublishSchemaOUT]
    total: int
    per_page: int


class KDPProductPublishAPIFilters(Schema):
    id: int = None
    title: str = None
    author: str = None
    asin: str = None
    isbn: str = None
    last_edit_date: str = None
    release_date: str = None
    status: str = None
    by_ids: list = None
    team: str = None
    format_book: str = None
    price: str = None
    currency: str = None


class KDPProductPublishSchemaUpdate(Schema):
    title: str = None
    author: str = None
    amazon_product_id: str = None
    asin: str = None
    isbn: str = None
    image_url: str = None
    kdp_account_id: str = None
    status: str = None
    format_book: str = None
    price: str = None
    currency: str = None
    trademark_level: str = None
    idea: str = None
    last_edit_date: str = None
    release_date: str = None


class AutomationProductSchemaUpdate(Schema):
    product: Any = None


class AutomationSaleSchemaUpdate(Schema):
    sale: str = None
    payment: str = None


class ErrorResponse(Schema):
    message: str


class AccountLiteOut(Schema):
    id: int
    username: str
    password: str
