from django.contrib.auth.models import BaseUserManager


class UserManager(BaseUserManager):
    def create_superuser(self, email="", password=None, **extra_fields):
        if not password:
            raise ValueError("User must have a password")
        user = self.model(email=email, **extra_fields)

        user.set_password(password)
        user.is_staff = True
        user.is_superuser = True
        user.save(using=self._db)
        return user
