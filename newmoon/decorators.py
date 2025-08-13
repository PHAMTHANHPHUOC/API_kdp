from django.contrib.auth.decorators import login_required
from django.shortcuts import render


def superuser_required(func):
    def wrapper(request, *args, **kwargs):
        decorated_view_func = login_required(request)
        if not decorated_view_func.user.is_authenticated:
            return decorated_view_func(request)

        if request.user.is_superuser:
            return func(request, *args, **kwargs)
        return render(request, "404.html")

    wrapper.__doc__ = func.__doc__
    wrapper.__name__ = func.__name__
    return wrapper


def role_required(roles):
    def inner(func):
        def wrapper(request, *args, **kwargs):
            decorated_view_func = login_required(request)
            if not decorated_view_func.user.is_authenticated:
                return decorated_view_func(request)

            if request.user.is_superuser or request.user.role in roles:
                return func(request, *args, **kwargs)
            return render(request, "404.html")

        wrapper.__doc__ = func.__doc__
        wrapper.__name__ = func.__name__
        return wrapper
    return inner