from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsOwnerOrReadOnly(BasePermission):
    """Anyone who can see a board may read it. Only its owner may change or delete it."""

    message = "Only the owner of this board can change it."

    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:  # GET, HEAD, OPTIONS only read
            return True
        return obj.owner == request.user
