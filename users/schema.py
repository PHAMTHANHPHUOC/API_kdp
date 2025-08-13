from typing import Optional

from ninja import ModelSchema, Schema
from django.contrib.auth import get_user_model
from ninja.files import UploadedFile

User = get_user_model()


class UserProfileSchema(ModelSchema):
    class Config:
        model = User
        model_fields = ['id', 'username', 'email']


class UpdateUserProfileSchema(Schema):
    firstname: str = None
    lastname: str = None
    bod: str = None
