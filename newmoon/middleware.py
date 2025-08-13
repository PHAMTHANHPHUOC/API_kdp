from django.http import HttpResponse
from django.shortcuts import render
from django.template.response import TemplateResponse

from users.models import ExternalIP


class BlockMobileMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip = x_forwarded_for.split(',')[0]
            else:
                ip = request.META.get('REMOTE_ADDR')
            if request.user.is_superuser:
                return self.get_response(request)
            else:
                external_ip = ExternalIP.objects.filter(mac__icontains=ip).first()
                if external_ip:
                    return self.get_response(request)
                else:
                    return render(request, '404.html')
        return self.get_response(request)
