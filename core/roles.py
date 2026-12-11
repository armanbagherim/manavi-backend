from django.apps import apps
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

ROLE_CONFIG = {
    "Teacher": {
        "models": [
            "courses.category",
            "courses.course",
            "courses.chapter",
            "courses.episode",
            # "account.teacheruserproxy",
            # "account.normaluserproxy",
            # "account.newuserproxy",
        ],
        "perms": ["view", "change", "add", "delete"],
    },
    "Writer": {
        "models": [
            "blog.category",
            "blog.tag",
            "blog.post",
            # "account.writeruserproxy",
        ],
        "perms": ["view", "change", "add", "delete"],
    },
    "Operator": {
        "models": [
            "community.gratitudepost",
            "community.gratitudereaction",
            "community.gratituderepost",
            "community.gratitudereply",
            "base.comment",
            "base.commentreply",
            "base.userreview",
            "community.event",
            "community.eventticket",
            "community.donation",
            "community.donationcampaign",
        ],
        "perms": ["view", "change", "add", "delete"],
    },
}


def setup_roles():
    """
    Create groups and assign permissions based on ROLE_CONFIG
    Always updates existing groups with current permissions
    """
    for role, config in ROLE_CONFIG.items():
        group, created = Group.objects.get_or_create(name=role)

        if created:
            print(f"Created group: {role}")
        else:
            print(f"Updating existing group: {role}")

        perms = []
        for model_path in config["models"]:
            try:
                app_label, model_name = model_path.lower().split(".")
                model = apps.get_model(app_label, model_name)
                ct = ContentType.objects.get_for_model(model)

                for perm_prefix in config["perms"]:
                    codename = f"{perm_prefix}_{model._meta.model_name}"
                    try:
                        perm = Permission.objects.get(codename=codename, content_type=ct)
                        perms.append(perm)
                    except Permission.DoesNotExist:
                        print(f"Permission not found: {codename} for {model_path}")
                        continue
            except Exception as e:
                print(f"Error processing model {model_path}: {e}")
                continue

        # Always update permissions (clear and set new ones)
        group.permissions.clear()
        group.permissions.set(perms)
        print(f"Set {len(perms)} permissions for group: {role}")


def has_permission(user, permission):
    """
    Check whether a user has a role (group name) or a Django permission codename.
    Superusers always pass; anonymous users never do.
    """
    if user is None or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    if user.groups.filter(name=permission).exists():
        return True
    return user.has_perm(permission)


def get_user_permissions(user):
    """
    Get user's group-based permissions
    """
    if user.is_superuser:
        return "Admin"

    user_groups = user.groups.all()
    if user_groups.exists():
        # Return the first group name (assuming one group per user)
        return user_groups.first().name

    return None
