from django.core.management.base import BaseCommand
from core.roles import setup_roles


class Command(BaseCommand):
    help = "Set up roles and permissions for different user groups"

    def handle(self, *args, **options):
        self.stdout.write("Setting up roles and permissions...")

        try:
            setup_roles()
            self.stdout.write(self.style.SUCCESS("Successfully set up roles and permissions!"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error setting up roles: {e}"))
