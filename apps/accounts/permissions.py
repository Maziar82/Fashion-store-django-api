from rest_framework import permissions


class IsOwner(permissions.BasePermission):
    """Object-level permission: only the owning user may access the object."""

    def has_object_permission(self, request, view, obj):
        owner = getattr(obj, "user", obj)
        return owner == request.user


class IsStaffOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_staff or request.user.role in ("staff", "admin"))
        )
