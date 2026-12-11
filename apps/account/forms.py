from typing import Any

from unfold.forms import UserCreationForm


class AdminUserCreationForm(UserCreationForm):
    """
    A AdminCreationForm.
    """

    def __init__(self, *args, **kwargs):
        super(UserCreationForm, self).__init__(*args, **kwargs)

    def save(self, commit: bool = True) -> Any:
        self.instance.is_staff = True
        self.instance.is_superuser = True
        self.instance.is_verified = True
        self.instance.is_admin_verified = True
        return super().save(commit)


class NormalUserCreationForm(UserCreationForm):
    """
    A UserCreationForm.
    """

    def __init__(self, *args, **kwargs):
        super(UserCreationForm, self).__init__(*args, **kwargs)

    def save(self, commit: bool = True) -> Any:
        self.instance.is_staff = False
        self.instance.is_superuser = False
        return super().save(commit)
