from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from quizzes.importer import import_questions


class Command(BaseCommand):
    help = "Import questions from a .json or .csv file (see quizzes/importer.py for the format)."

    def add_arguments(self, parser):
        parser.add_argument("path")

    def handle(self, *args, **opts):
        path = Path(opts["path"])
        if not path.exists():
            raise CommandError(f"File not found: {path}")
        fmt = "csv" if path.suffix.lower() == ".csv" else "json"
        created, errors = import_questions(path.read_text(encoding="utf-8-sig"), fmt)
        self.stdout.write(self.style.SUCCESS(f"Imported {created} question(s)."))
        for e in errors:
            self.stderr.write(e)
