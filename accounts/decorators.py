from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from .models import CustomUser


def role_required(*allowed_roles):
    """Restrict view access to authenticated users with one of the specified roles."""
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if user.is_super_admin and CustomUser.Role.SUPER_ADMIN in allowed_roles:
                return view_func(request, *args, **kwargs)
            if not user.is_super_admin and user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied('You do not have permission to access this page.')
        return _wrapped
    return decorator


def get_landowner_profile(user):
    """Return the Landowner profile associated with a Landowner user, if present."""
    if not user or not user.is_authenticated:
        return None
    return getattr(user, 'landowner_profile', None)

