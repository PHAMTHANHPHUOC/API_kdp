import os

from firebase_admin import credentials, db, initialize_app
from django.conf import settings


def _get_realtime_db():
    cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS)
    initialize_app(cred, {
        'databaseURL': os.environ.get("FIREBASE_REALTIME_DB_URL")
    })
    return db.reference()


realtime_db = _get_realtime_db()