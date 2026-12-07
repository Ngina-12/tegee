from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Custom user from day one. Roles (Admin, Accountant) are Django Groups."""
