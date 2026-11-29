from collections import Counter

from django.core.management import call_command
from django.test import TestCase

from quizzes.bank import build_all, check
from quizzes.i18n import stage_names
from quizzes.models import AnswerOption, LearningLevel, Question


class QuestionBankTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0)

    def test_every_generated_question_is_well_formed(self):
        bad = [(q["language"], q["level"], check(q)) for q in build_all() if check(q)]
        self.assertEqual(bad, [])

    def test_every_level_has_questions(self):
        self.assertEqual(LearningLevel.objects.count(), 1000)
        per_level = Counter(Question.objects.values_list("level_id", flat=True))
        self.assertEqual(len(per_level), 1000)
        self.assertGreaterEqual(min(per_level.values()), 8)

    def test_seed_twice_does_not_duplicate(self):
        before = Question.objects.count()
        call_command("seed", verbosity=0)
        self.assertEqual(Question.objects.count(), before)

    def test_stage_titles_translated(self):
        for slug in ("html-css", "sql", "django", "react", "dsa"):
            stages = stage_names(slug)
            self.assertEqual(len(stages), 10)
            self.assertTrue(all(en and ta and hi for en, ta, hi in stages), slug)
        level = LearningLevel.objects.get(language__slug="sql", number=1)
        self.assertNotEqual(level.title_ta, "")
        self.assertNotEqual(level.title_hi, "")

    def test_new_rows_can_be_added_after_bulk_load(self):
        level = LearningLevel.objects.get(language__slug="python", number=1)
        q = Question.objects.create(level=level, text_en="Extra?", explanation_en="Because.")
        AnswerOption.objects.create(question=q, text_en="Yes", is_correct=True)
        self.assertTrue(Question.objects.filter(pk=q.pk).exists())
