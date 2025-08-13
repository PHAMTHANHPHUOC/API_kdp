from .base import *
from .base import env

DEBUG = False

# noi no render static file bang lenh python manage.py collecstatic chua vao cho nay.
# thong bao cho nginx tim kiem staticfile o day
STATIC_ROOT = BASE_DIR / "staticfiles"

# ALLOWED_HOSTS = ["localhost", "0.0.0.0", "127.0.0.1", "newmoon.local"]

ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["eoffice.thenewmoonteam.com", "thenewmoonteam.com", "192.168.249.114"])

# SECURITY
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#secure-proxy-ssl-header
# SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# https://docs.djangoproject.com/en/dev/ref/settings/#secure-ssl-redirect
# SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=True)
# https://docs.djangoproject.com/en/dev/ref/settings/#session-cookie-secure
# SESSION_COOKIE_SECURE = True
# https://docs.djangoproject.com/en/dev/ref/settings/#csrf-cookie-secure
# CSRF_COOKIE_SECURE = True
# https://docs.djangoproject.com/en/dev/topics/security/#ssl-https
# https://docs.djangoproject.com/en/dev/ref/settings/#secure-hsts-seconds
# TODO: set this to 60 seconds first and then to 518400 once you prove the former works
# SECURE_HSTS_SECONDS = 60
# https://docs.djangoproject.com/en/dev/ref/settings/#secure-hsts-include-subdomains
# SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool(
#     "DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS", default=True
# )
# https://docs.djangoproject.com/en/dev/ref/settings/#secure-hsts-preload
# SECURE_HSTS_PRELOAD = env.bool("DJANGO_SECURE_HSTS_PRELOAD", default=True)
# https://docs.djangoproject.com/en/dev/ref/middleware/#x-content-type-options-nosniff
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

ROLLBAR = {
    'access_token': 'c5ceb0e17b4e41659e7affc02ff79a63',
    'environment': 'production',
    'branch': 'master',
    'root': str(BASE_DIR),
    'patch_debugview': False,
}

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
  "project_id": "eoffice-e3c4b",
  "private_key_id": "17138b17a6e8e984155e8b3168ccb6287f40d159",
  "private_key": "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQCtE6iSvibbozg3\nZ9Rabs8RIa7bnrF0lNbx6+WhTx2F70BkW9YnBBn2JR4UrAb0iiYi+yrDyJGNNIgs\ndeNs2ebQrnxYUwrqLeik3fKJprN5i8MN+TJkKPzrrM4XhJFjA02EL6wWlk73TuT4\nykWZ1+9UgQqmd6WPIXIEcc0n5TvKV10OFbUet3FS1ics+C+KdCRZ4qneVwSxIJUd\nUPtg3jfNm1CQCO63V5nMFUXDH/V090azm6IBbN7XL9P5iKmmy/DwR2oYrnTCrd6T\nnJ5RwQ7unxZy+Vvng2uQaWsCCazCPjP5m6vMHuIDhiJgoWuS30l8PCwsQVKu6Bsb\nH9X1ILCZAgMBAAECggEADiZ0mn67/ypvVUeClI9i4L2WWRodDwqy+7dzudL8Km/+\n0NWzT6BMHeEEZKzfd4AqxKLKHC5A1cCzcdMd/QKTSbQ75VEj+M5rd7zPo5818c+F\nhHxyhfIJIs/16SiE/6MMl0YtTySkOYYnpHGN7DLvCPa94xGwJWB9VmcWRPDYb3i/\nlaplckLI01aao08FL7VhJKbJ+7XQhPd/3O3ouf4lt5FOzCtM/loFbLDzOtDszSRS\n6om25hqdEfTtToU7B6d1TYZJ+b7TV0LbPGII/jvfP9LIx3eckl+QOk6aNXhUP2bm\nsA4GSdoerrDiJKpTEWruzQDGwk4QDpAtvB4CGLsGqwKBgQDeEdnhBAus540XWKw2\nV1SV3f+tI7AHiO7pcikWzlAowKFauydEu0z8nAG/RnzcUHmfDTCn8LzFL37pLWtH\n8UFJ3a+4oF07te603+1K8AhjK9hwOfFmscuFzvWfz++z6q3QZQYdiSWT3CXpNUy+\nIutSp3OWre5QBNMmdX1KdNwZvwKBgQDHhXj3AN1RkGwDPnFSY/pgwQZdgi71khuR\nJnyiXvrL6/SsQ49DSagFK+lGLdpmi3Ejlp73m8dsBWwfiY7cpJwPbPhVhPMjiTMH\nn+kvqNTLQGqg5dhTcrl9CrCiNoOrtlsbeJJAjm8pqQ1Ygmc2vD2DUPgzkrSTPppu\n+nQSCttbpwKBgQCs0YOXw4g6hPCeLJnIqGnhP6TL3ywMkRosfnVPlDt5m392lpNW\nv9SH+fi6HGbrJY2go6kr6QNfCTlgycHlePDwRR+NNO+ZmlosVN/cI7TDSMnlfJJK\n8y6J8afhOPc4MvgVZ6k8rxCZYwf1107j4VT1O++OYclGaJrSITjiCtOHDQKBgHjq\n9SKNDZQu+KcGotsR6F3W3aqyCQ+e2sIfFw24jjoj6Aa2cw6OhxuLPzbe9yuKeqjc\n0b6yVCutJZf/X+tsf4ABxIbfqhLxRVHrogDWSxBbG8QjR/Va4/taDS5h526bd5+w\ndMJXEBupboMjlLXhY05ANgvbb0CFgkab1thQaBylAoGAbcjOLqqGsZesHjqEh4i1\nWnA4uN1KtCm8JI3xyPDhmeYYTvX0xpGkd1YHlIRGQ5n8XLuVkeoRL1XOYGZ4auHr\nCgFhFJBEifGSJxpqsVNbzksU7lVFJCsECsXMYaQVXwROAKTaqWnYsSBcopH5jm61\n+rBVUsK2OPSq+pjCxx3bnEo=\n-----END PRIVATE KEY-----\n",
  "client_email": "firebase-adminsdk-fl13w@eoffice-e3c4b.iam.gserviceaccount.com",
  "client_id": "101592834432346534726",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token",
  "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
  "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/firebase-adminsdk-fl13w%40eoffice-e3c4b.iam.gserviceaccount.com",
  "universe_domain": "googleapis.com"
}

if not DEBUG:
    import sentry_sdk

    sentry_sdk.init(
        dsn="https://b0747f661dfd3a71d966c8563955c469@o550332.ingest.us.sentry.io/4507191329685504",
        # Set traces_sample_rate to 1.0 to capture 100%
        # of transactions for performance monitoring.
        traces_sample_rate=1.0,
        # Set profiles_sample_rate to 1.0 to profile 100%
        # of sampled transactions.
        # We recommend adjusting this value in production.
        profiles_sample_rate=1.0,
    )
