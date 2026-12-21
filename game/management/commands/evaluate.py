"""`python manage.py evaluate`: 20 games AI vs 20 games baseline. Owner: Loic.

TODO step 4.
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Compare the AI advisor with the rotation baseline over 20 games."

    def handle(self, *args, **options):
        self.stdout.write("Not implemented yet (step 4).")
