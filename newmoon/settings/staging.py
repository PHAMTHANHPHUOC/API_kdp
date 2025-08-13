from .base import *
from .base import env

DEBUG = False

# noi no render static file bang lenh python manage.py collecstatic chua vao cho nay.
# thong bao cho nginx tim kiem staticfile o day
STATIC_ROOT = BASE_DIR / "staticfiles"

# ALLOWED_HOSTS = ["localhost", "0.0.0.0", "127.0.0.1", "newmoon.local"]

ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["192.168.249.141"])

# # SECURITY
# # ------------------------------------------------------------------------------
# # https://docs.djangoproject.com/en/dev/ref/settings/#secure-proxy-ssl-header
# # SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# # https://docs.djangoproject.com/en/dev/ref/settings/#secure-ssl-redirect
# # SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=True)
# # https://docs.djangoproject.com/en/dev/ref/settings/#session-cookie-secure
# SESSION_COOKIE_SECURE = True
# # https://docs.djangoproject.com/en/dev/ref/settings/#csrf-cookie-secure
# CSRF_COOKIE_SECURE = True
# # https://docs.djangoproject.com/en/dev/topics/security/#ssl-https
# # https://docs.djangoproject.com/en/dev/ref/settings/#secure-hsts-seconds
# # TODO: set this to 60 seconds first and then to 518400 once you prove the former works
# SECURE_HSTS_SECONDS = 60
# # https://docs.djangoproject.com/en/dev/ref/settings/#secure-hsts-include-subdomains
# SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool(
#     "DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS", default=True
# )
# # https://docs.djangoproject.com/en/dev/ref/settings/#secure-hsts-preload
# SECURE_HSTS_PRELOAD = env.bool("DJANGO_SECURE_HSTS_PRELOAD", default=True)
# # https://docs.djangoproject.com/en/dev/ref/middleware/#x-content-type-options-nosniff
# SECURE_CONTENT_TYPE_NOSNIFF = env.bool(
#     "DJANGO_SECURE_CONTENT_TYPE_NOSNIFF", default=True
# )

# ADMIN
# ------------------------------------------------------------------------------
# Django Admin URL regex.
ADMIN_URL = env("DJANGO_ADMIN_URL")

DEFAULT_FILE_STORAGE = "storages.backends.s3boto3.S3Boto3Storage"

AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY")
AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME")
AWS_S3_ENDPOINT_URL = os.environ.get("AWS_S3_ENDPOINT_URL")
AWS_LOCATION = os.environ.get("AWS_LOCATION")
AWS_LOCATION_KDP = os.environ.get("AWS_LOCATION_KDP")

CORS_ALLOWED_ORIGINS = (
    u'https://www.amazon.com',
    u'https://amazon.com',
    u'https://amazon.de',
    u'https://www.amazon.de',
    u'https://www.amazon.ca',
    u'https://amazon.ca',
    u'https://www.amazon.co.uk',
    u'https://amazon.co.uk',
    u'https://www.amazon.in',
    u'https://amazon.in',
    u'https://www.amazon.es',
    u'https://amazon.es',
    u'https://www.amazon.it',
    u'https://amazon.it',
    u'https://www.amazon.fr',
    u'https://amazon.fr',
    u'https://www.amazon.nl',
    u'https://amazon.nl',
    u'https://www.amazon.com.br',
    u'https://amazon.com.br',
    u'https://www.amazon.com.mx',
    u'https://amazon.com.mx',
    u'https://www.amazon.com.au',
    u'https://amazon.com.au'

)

# ROLLBAR = {
#     'access_token': 'c5ceb0e17b4e41659e7affc02ff79a63',
#     'environment': 'production',
#     'branch': 'master',
#     'root': str(BASE_DIR),
#     'patch_debugview': False,
# }

GGSHEET_JSON_CONFIG = {
    "type": "service_account",
    "project_id": "intrepid-pagoda-345204",
    "private_key_id": "4d3bcd24975ab1880f7d1c75eac5d64d2b8bfaf6",
    "private_key": "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQC7s1LnewDYtjFu\noInrE9bizXNNul6EdEE4w6NPqt3sLQEGFzNwHla0Sh8ZgaRx7Axr/PsDiLu9O2Fp\nBKTvFXe/784JpCmNK1CgoiUg0zmaHelHn3ciufETNN/IW87kXEbJ6Y4L4n+3MVfU\n1xjvZ07xSMbM5uuabTHnoll+m1O2GLjBvb9UKNTMm/p2lc/TLOHRG54GiLGuiLE3\n5jJ+k4zU+dMxDyT4z/GVWg+jV47dXP73s8TIqFFsMM9DxVL2rape/6jGuqIfJ3Kt\ndmhOb/7Hm8wkbZ8BNXMJvfUnhPKrIkbxEc3rnq5/a1U0UizGBuBPVxKfJL4+PFMX\n3Hr1rsCjAgMBAAECggEAHXnJVh1Egm5cuuZZDOJ+XKWDgDxOesxq2vLWDZJj6/fG\nm7c/APyyrvieLk+OjG6o0LiB5Anaju/pRH2nN6hjuBonfUTGBauSAM0VuYmSF81a\nBJZai3MvFCNkf76dxydlMnC2js/l2yso2NK30WNOy/3wF4itN6tYKpZIfuT+M1p6\nFuF5LFv1YcyAqNhXWZis66rqyfTUjLg0+fxXbLovfinNCn+rEpJ9WYg8HzGw8080\nqhHyMulMNsdCX+2eVm7rVgnCVphazRVHPXa28TbuZjmn8Nab0T0TDG8hVege6wo4\nIURYyI40IuZKDb/EExMIYYwqsmz1KlAGsJykbdpGoQKBgQDuCd54Wr14lI9uC1WB\nQzIRkOiSf5mPky2ONMwPbDzzKmNfsWHA6DaS3sI4uj5rRKvNItwZsIKLa8ORTfFo\nyYwXHPxlMfZVf/S7UHoHbc54Rda2Bdd4D+8csKUKiLVAqvLHG7ZKswOjk7f413LT\nGrySgvrETjv+81RxwBTdyaDJUQKBgQDJ3RZF/eS81EfBRuJ5toJ7kciSImi/pfI3\nJbpPa9Awib79056PTIyaXrrrz5+B6YfHfpABq14JU6Ufd79YYJcQLbq4eWEbRszr\n+qy4XwE8SSu0xfYtHXq7f/0BNrmekdr/GIgYPyPAk5nmFWd8BlYmP/8rc8AWbfUd\nCLqHaULtswKBgFx99zS6xW5qA0VWIBZG/th2fvgVnpx8KrJb74J6o0A1E0Hmkb48\nPKBa8ArMy14w47Sku/M7c64q5GW8bHY0Ajwk5imH/ViBjJ2QCqqCTzzKnkBCCtQ7\nFMUIGkj6j7sd8ZHOQcnKvzo7Nrv5M0O12tnvDPNkFsnc0M4WPcVkCBbRAoGAG2nO\n0Ip+ObaKWBEMSIMkjStrFY1etEgQ8LRK7OYzS6QpL8dBTSyUG5Kpx8RWYQoZylnB\nrLhc+N9HGVLlxVa4rRXIuayiJ1YiFhngwtkEDe/R46bOm6nZNQVYkoWgB4y/NM1c\nDg7lCA4DZF+bwhgKMv+V44zAlUsxclPxINqGoEkCgYEA2xohGaY7DpHitQ5Nro50\nfOQqdPS1d6Tk4G3oWGt0WLAygjBVv7HTLdm/HdzeKrWhp9+7OB90FKcbVNv+eSbM\nuZIbdGQIT05kXtXcXVKaxsYh1JXQfV3kaqh6CnG8+vUormq1BjWOXj650jdMOj7m\nR8xyyh/Y4kiTrPLkVC9xVTo=\n-----END PRIVATE KEY-----\n",
    "client_email": "sheet-api-connect@intrepid-pagoda-345204.iam.gserviceaccount.com",
    "client_id": "100258013809840796611",
    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    "token_uri": "https://oauth2.googleapis.com/token",
    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
    "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/sheet-api-connect%40intrepid-pagoda-345204.iam.gserviceaccount.com"
}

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
