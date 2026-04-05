from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdmin(BasePermission):
    """Only admin users."""
    message = "You must be an admin to perform this action."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_admin)


class IsAnalystOrAdmin(BasePermission):
    """Analysts and admins."""
    message = "You must be an analyst or admin to perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in ("analyst", "admin")
        )


class IsAdminOrReadOnly(BasePermission):
    """
    Read access for any authenticated user.
    Write access only for admins.
    """
    message = "You must be an admin to modify data."

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_admin


class CanAccessRecords(BasePermission):
    """
    - Viewers: GET (list/retrieve) only
    - Analysts: GET only
    - Admins: full CRUD
    """
    message = "You do not have permission to perform this action on records."

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True  # all authenticated users can read
        return request.user.is_admin  # only admins can write


class CanAccessDashboard(BasePermission):
    """Viewers, analysts and admins can all view dashboard summaries."""
    message = "Authentication required to access dashboard."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)
