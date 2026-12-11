from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from .services import BasketService


@receiver(user_logged_in)
def handle_basket_assignment_on_login(sender, request, user, **kwargs):
    """
    Handle basket assignment when user logs in.
    Uses BasketService which leverages django_lifecycle hooks.
    """
    BasketService.assign_session_basket_to_user(request, user)
