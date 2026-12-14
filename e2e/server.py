"""Playwright's loopback-only server always uses a new, temporary database."""

import os
import sys
from tempfile import TemporaryDirectory

import django
from django.contrib.auth import get_user_model
from django.core.management import call_command


def main():
    with TemporaryDirectory(prefix="askme-test-") as data_dir:
        os.environ.update(
            DATA_DIR=data_dir,
            DJANGO_SETTINGS_MODULE="config.settings",
            DJANGO_ENV="development",
            OWNER_USERNAME="test-owner",
        )
        django.setup()
        call_command("migrate", interactive=False, verbosity=0)
        get_user_model().objects.create_superuser(
            "test-owner", password=os.environ["E2E_PASSWORD"]
        )
        call_command("runserver", sys.argv[1], use_reloader=False, verbosity=0)


if __name__ == "__main__":
    main()
