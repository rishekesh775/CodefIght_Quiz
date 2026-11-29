"""Bulk question import from JSON or CSV with per-row validation.

JSON: a list of objects
  {"language": "python", "level": 1, "topic": "...", "kind": "concept", "difficulty": "easy",
   "code": "", "xp": 10,
   "text": {"en": "", "ta": "", "hi": ""}, "hint": {...}, "explanation": {...},
   "options": [{"text": {"en": "", "ta": "", "hi": ""}, "correct": true}, ... 4 items]}

CSV columns: language, level, topic, kind, difficulty, code, xp, text_en/ta/hi, hint_en/ta/hi,
  explanation_en/ta/hi, opt1_en/ta/hi ... opt4_en/ta/hi, correct (1-4)
"""
import csv
import io
import json

from django.db import transaction

from .models import AnswerOption, LearningLevel, Question

KINDS = {k for k, _ in Question.KINDS}
DIFFS = {"easy", "medium", "hard"}
LANGS = ("en", "ta", "hi")


class RowError(Exception):
    pass


def _rows_from_csv(text):
    rows = []
    for rec in csv.DictReader(io.StringIO(text)):
        g = lambda k: (rec.get(k) or "").strip()
        try:
            correct = int(g("correct"))
        except ValueError:
            correct = 0
        rows.append({
            "language": g("language"), "level": g("level"), "topic": g("topic"),
            "kind": g("kind") or "concept", "difficulty": g("difficulty") or "easy",
            "code": rec.get("code") or "", "xp": g("xp") or 10,
            "text": {l: g(f"text_{l}") for l in LANGS},
            "hint": {l: g(f"hint_{l}") for l in LANGS},
            "explanation": {l: g(f"explanation_{l}") for l in LANGS},
            "options": [{"text": {l: g(f"opt{i}_{l}") for l in LANGS}, "correct": i == correct} for i in range(1, 5)],
        })
    return rows


def parse(text, fmt):
    if fmt == "csv":
        return _rows_from_csv(text)
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("JSON must be a list of question objects.")
    return data


def _create(row):
    lang_slug = str(row.get("language", "")).strip()
    try:
        number = int(row.get("level"))
    except (TypeError, ValueError):
        raise RowError("level must be a number from 1 to 100")
    level = LearningLevel.objects.filter(language__slug=lang_slug, number=number).first()
    if not level:
        raise RowError(f"no level {number} for language '{lang_slug}' (run the seed command first)")
    text = row.get("text") or {}
    expl = row.get("explanation") or {}
    if not (text.get("en") or "").strip():
        raise RowError("English question text is required")
    if not (expl.get("en") or "").strip():
        raise RowError("English explanation is required")
    kind, diff = row.get("kind") or "concept", row.get("difficulty") or "easy"
    if kind not in KINDS:
        raise RowError(f"kind must be one of {sorted(KINDS)}")
    if diff not in DIFFS:
        raise RowError(f"difficulty must be one of {sorted(DIFFS)}")
    options = row.get("options") or []
    if not isinstance(options, list) or any(not isinstance(o, dict) for o in options):
        raise RowError("options must be a list of objects with text and correct")
    if len(options) != 4:
        raise RowError("exactly 4 answer options are required")
    if sum(1 for o in options if o.get("correct")) != 1:
        raise RowError("exactly 1 option must be marked correct")
    if any(not (o.get("text") or {}).get("en", "").strip() for o in options):
        raise RowError("every option needs English text")
    texts = [o["text"]["en"].strip().lower() for o in options]
    if len(set(texts)) != 4:
        raise RowError("answer options must be different from each other")
    if Question.objects.filter(level=level, text_en=text["en"].strip()).exists():
        raise RowError("duplicate: this question already exists in that level")
    try:
        xp = int(row.get("xp") or 10)
    except (TypeError, ValueError):
        raise RowError("xp must be a number")
    if not 1 <= xp <= 100:
        raise RowError("xp must be between 1 and 100")
    hint = row.get("hint") or {}
    q = Question.objects.create(
        level=level, topic=row.get("topic", ""), kind=kind, difficulty=diff, code=row.get("code", "") or "", xp=xp,
        **{f"text_{l}": (text.get(l) or "").strip() for l in LANGS},
        **{f"hint_{l}": (hint.get(l) or "").strip() for l in LANGS},
        **{f"explanation_{l}": (expl.get(l) or "").strip() for l in LANGS})
    for i, o in enumerate(options):
        AnswerOption.objects.create(
            question=q, order=i, is_correct=bool(o.get("correct")),
            **{f"text_{l}": (o["text"].get(l) or "").strip() for l in LANGS})
    return q


def import_questions(text, fmt="json"):
    """Returns (created_count, [error strings]). Valid rows are saved; bad rows are reported."""
    try:
        rows = parse(text, fmt)
    except Exception as exc:  # malformed file
        return 0, [f"Could not read file: {exc}"]
    created, errors = 0, []
    for idx, row in enumerate(rows, start=1):
        try:
            with transaction.atomic():
                _create(row)
            created += 1
        except RowError as exc:
            errors.append(f"Row {idx}: {exc}")
        except Exception as exc:
            errors.append(f"Row {idx}: unexpected problem ({exc})")
    return created, errors
