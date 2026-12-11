"""
Permission helper functions for admin panel
These functions are designed to be imported without causing Django initialization conflicts
"""


def is_superuser_only(request):
    """Check if user is superuser only"""
    return request.user.is_superuser


def is_superuser_or_teacher(request):
    """Check if user is superuser or in Teacher group"""
    return request.user.is_superuser or request.user.groups.filter(name="Teacher").exists()


def is_superuser_or_writer(request):
    """Check if user is superuser or in Writer group"""
    return request.user.is_superuser or request.user.groups.filter(name="Writer").exists()


def is_teacher_only(request):
    """Check if user is in Teacher group only (not superuser)"""
    return request.user.groups.filter(name="Teacher").exists()


def is_writer_only(request):
    """Check if user is in Writer group only (not superuser)"""
    return request.user.groups.filter(name="Writer").exists()


def has_any_group_access(request):
    """Check if user has access to any group (superuser, teacher, or writer)"""
    return request.user.is_superuser or request.user.groups.filter(name__in=["Teacher", "Writer"]).exists()
