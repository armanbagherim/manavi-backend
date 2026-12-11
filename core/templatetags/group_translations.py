from django import template
from django.utils.translation import gettext as _

register = template.Library()


@register.filter
def translate_group_name(group_name):
    """
    Translate group names from English to Persian
    """
    translations = {
        "Teacher": _("Teacher"),  # This will use the translation from .po file
        "Writer": _("Writer"),  # This will use the translation from .po file
        "-": _("Admin"),
    }

    return translations.get(group_name, group_name)
