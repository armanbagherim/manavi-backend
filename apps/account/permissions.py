from rest_framework.permissions import SAFE_METHODS, IsAuthenticated


class IsSuperUser(IsAuthenticated):
    def has_permission(self, request, view):
        if request.user and request.user.is_superuser:
            return True

    def has_object_permission(self, request, view, obj):
        if request.user and request.user.is_superuser:
            return True
