from ninja import NinjaAPI
from kdp.api import router as kdp_router
from kdp.api import public_router as public_kdp_router
from users.api import router as user_router
from users.api import public_router as public_user_router
from ninja.security import HttpBasicAuth, django_auth
from django.contrib.auth import authenticate as django_authenticate
from browser.api import router as browser_router
from browser.api import public_router as public_browser_router
from resources.api import router as resource_router
from resources.api import public_router as public_resource_router


class BasicAuth(HttpBasicAuth):
    def authenticate(self, request, username, password):
        user = django_authenticate(username=username, password=password)
        if user:
            return user


api = NinjaAPI(csrf=True, auth=django_auth, urls_namespace="api", version="1.0.0")
api_public = NinjaAPI(csrf=False, auth=BasicAuth(), urls_namespace="public_api", version="2.0.0")


api.add_router(prefix="/kdp/", router=kdp_router,)
api.add_router(prefix="/user/", router=user_router,)
api.add_router(prefix="/browser/", router=browser_router,)
api.add_router(prefix="/resources/", router=resource_router,)

api_public.add_router(prefix="/browser/", router=public_browser_router,)
api_public.add_router(prefix="/kdp/", router=public_kdp_router,)
api_public.add_router(prefix="/user/", router=public_user_router,)
api_public.add_router(prefix="/resources/", router=public_resource_router,)
