#!/usr/bin/env python
import os, sys

LOCAL_COMMANDS = {"migrate", "runserver", "test", "seed", "shell", "createsuperuser", "makemigrations", "import_questions"}

if __name__ == "__main__":
    # Local development convenience only: these commands default to DEBUG=1. Production (gunicorn/wsgi) never does.
    if len(sys.argv) > 1 and sys.argv[1] in LOCAL_COMMANDS:
        os.environ.setdefault("DJANGO_DEBUG", "1")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
