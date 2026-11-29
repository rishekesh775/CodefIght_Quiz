"""Fast bulk loader for the generated question bank."""
from django.core.management.color import no_style
from django.db import connection, transaction
from django.db.models import Max

from quizzes.models import AnswerOption, LearningLevel, Question

LANGS = ("en", "ta", "hi")


def load_bank(questions):
    """Insert question dicts (importer format). Returns the number of questions created."""
    levels = {(lv.language.slug, lv.number): lv.id for lv in LearningLevel.objects.select_related("language")}
    qid = Question.objects.aggregate(m=Max("id"))["m"] or 0
    oid = AnswerOption.objects.aggregate(m=Max("id"))["m"] or 0
    qs, os_ = [], []
    for q in questions:
        level_id = levels.get((q["language"], q["level"]))
        if not level_id:
            continue
        qid += 1
        qs.append(Question(
            id=qid, level_id=level_id, topic=q["topic"], kind=q["kind"], difficulty=q["difficulty"], code=q["code"], xp=q["xp"],
            **{f"text_{l}": q["text"].get(l, "") for l in LANGS},
            **{f"hint_{l}": q["hint"].get(l, "") for l in LANGS},
            **{f"explanation_{l}": q["explanation"].get(l, "") for l in LANGS}))
        for i, o in enumerate(q["options"]):
            oid += 1
            os_.append(AnswerOption(id=oid, question_id=qid, order=i, is_correct=bool(o["correct"]),
                                    **{f"text_{l}": o["text"].get(l, "") for l in LANGS}))
    with transaction.atomic():
        Question.objects.bulk_create(qs, batch_size=1000)
        AnswerOption.objects.bulk_create(os_, batch_size=2000)
    with connection.cursor() as cur:
        for stmt in connection.ops.sequence_reset_sql(no_style(), [Question, AnswerOption]):
            cur.execute(stmt)
    return len(qs)
