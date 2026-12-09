from functools import wraps
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def is_teacher(user):
    return (
        user.is_authenticated
        and not user.is_superuser
        and user.groups.filter(name="Teacher").exists()
    )


def admin_only(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if is_teacher(request.user):
            return redirect("dashboard")
        return view(request, *args, **kwargs)
    return wrapper
