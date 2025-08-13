from .base import *

DEBUG = True

ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=['newmoon.local'])

DEFAULT_FILE_STORAGE = "storages.backends.s3boto3.S3Boto3Storage"
# STATICFILES_STORAGE = "storages.backends.s3boto3.S3StaticStorage"

AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY")
AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME")
AWS_S3_ENDPOINT_URL = os.environ.get("AWS_S3_ENDPOINT_URL")
AWS_LOCATION = os.environ.get("AWS_LOCATION")
AWS_LOCATION_KDP = os.environ.get("AWS_LOCATION_KDP")


BROKER_URL = os.environ.get("CELERY_BROKER", "redis://redis:6379")
CELERY_BROKER_URL = os.environ.get("CELERY_BROKER", "redis://redis:6379")
CELERY_RESULT_BACKEND = os.environ.get("CELERY_BROKER", "redis://redis:6379")


# ROLLBAR = {
#     'access_token': 'c5ceb0e17b4e41659e7affc02ff79a63',
#     'environment': 'development',
#     'branch': 'master',
#     'root': str(BASE_DIR),
#     'patch_debugview': False,
# }


FIREBASE_CREDENTIALS = {
  "type": "service_account",
  "project_id": "eoffice-dev-ce739",
  "private_key_id": "c86f86f1cd597f37b03e5580f730644a96dbb0de",
  "private_key": "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQDqhz/CWupNe7D2\novc6MXteaIivrCyTNzcahbg0LklNWEHQ90inmbiB4uEnLABZuXwK+u8ZlwFLOQzA\nf7Gu10P2xQmnqw6TD/fxWRTyI4uGWE4wmn/8PEwAbkZXrMuYrVh323o6pqZqN3m+\nfjOAYMIkJCdHqijFKjkFiA//yV3ixnO0HJn/9z5mlZl/Djzkqf0ZSknvXSPbiRpc\n1bD9GZj0C3vZZ3loC5poyJqY3cShQ539lZm/zyTxdveRi+qVayTHByoY5QsnN6Uc\nHLgkclc4W4QSaqqU5WuHGyVtQMMJwUWNpRdQRVUHeXsIx9SGK/sPJka+46YGj7hU\n2uv3Dnw9AgMBAAECggEABbE6rvDzTDt6/sF91qpqICR8DNIqUs29nKXaOV9WOsuw\nQpjTPp4l3aEwGHn3mDXpo3/rsGdQig7cbF+tDwf9Mk7IqTUm/r1zJdHPsauDMMOR\nQkS9uSri0q/ago5DHXWM9tEblQjZHoLc2u7H4+R1UdiUINJ/ItSfha7ZFJBCoxpk\nwTxg7WUZgSODNQ1mv8w89M8Oh6wpndFYQ2vy7BPIdM8KecqdB2CDQ/rVASEjbbyX\nB4zu4ifs39TFwv9gRo82YsGQU2sJeMZG9eWjdPy9gVqrARJHBRtXyzhoRQZH0tuJ\nr4a+ukBVj3NQCQpBsjy7JNqf25RnQfqpzC4dvFdOAQKBgQD7SlRlFhFcb98zPrRV\nRHFm/cFFZNLVD8JyMcW8xAI0rUOmR1rIZWqA17+QUf1qyByP2t4JIz8Ih1wr2/BS\nYgZHqLuEkKTz4jsN+x/1zqShVvPICsdIUZcIFhDAR+EF43mfAXfNMpGBvmdtxg9d\nP8+jNS3fWwXx6TG/KSnLbzyiXQKBgQDu7H8dPQucuL+SJoDG0OFX7In7hL4Hqgnq\nkPTA7ta3OcWWxxdlXt4LwPq4GNMr5Ly2WQNZ0wtwWz9ysY/oya+aEMjlv+4w1d88\nHeMBbgUZ+B+Tg+QsgEwY/0c0a1jzQaKMFvGziBKzxq1Hki1nUOn2LLrrAVRXda56\niXq+SMdjYQKBgFGWOnxvg8d9UvxyWV5t0Fvd+4gqSgF/EmS9IDQ/d2/e6V3tQN5b\nfw7B/aI/3IV030EdkIVq+iYsvJJI4Gf/B4bwk6FgzQ2Z4A6UADZwlycC8jd6uGUU\niHLJpzqmm7qrtmsXsOvghTmYtj//1DE0bJfSxkgEZ5O5YLtuA/HW9drJAoGBAIze\nA1RJ2b7dbpXM/cA7B6G/ZNtWuHPsXUxfiu714sLE3Sq416J8/I4RicFhYaBPjLQ2\nZzNeqy/jnNUSu7aUs2Qy4UAUmWtRrfzT4jPFmlxlXriq2q0iN7vFR0YwxJEn8Z6H\nKJqhb+VvDltUZFC19Dugw9QrRH8Mc4Lr6+KlJmoBAoGAfynecmPKJbElvYxo21ob\ntgorm0gKy4bVeQ+YKgqSDm9jrKnGfYkFUiNHbso9+VWINNepZLg1tWe9WlcOXPTg\nHnhhcOFR4LxR/2TzyZMRswB63sFMrpftiDNJ6LlOGe1ma06zi0j0Cb1l002sPKxz\ny0CkLQClWAsceNpxvdqgr7I=\n-----END PRIVATE KEY-----\n",
  "client_email": "firebase-adminsdk-l7s0x@eoffice-dev-ce739.iam.gserviceaccount.com",
  "client_id": "108000460408668259743",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token",
  "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
  "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/firebase-adminsdk-l7s0x%40eoffice-dev-ce739.iam.gserviceaccount.com",
  "universe_domain": "googleapis.com"
}