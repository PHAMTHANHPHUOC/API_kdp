from django.conf import settings
from django.shortcuts import render


def index(request):
    context = {
        'debug': settings.DEBUG
    }
    return render(
        request,
        'dashboard/index.html',
        context
    )


def update_profile_user(request):
    return render(request, 'account/update_profile.html')
