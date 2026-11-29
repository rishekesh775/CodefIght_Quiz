import json

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from . import services
from .importer import import_questions
from .models import AttemptAnswer, LearningLevel, Question, UserProgress


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0)
        cls.user = User.objects.create_user("tester", password="pw-12345-xyz")

    def post(self, name, data):
        return self.client.post(reverse(name), json.dumps(data), content_type="application/json")

    def play(self, slug, number, correct=True):
        level = LearningLevel.objects.get(language__slug=slug, number=number)
        start = self.post("api_start", {"level_id": level.id}).json()
        for q in start["questions"]:
            real = Question.objects.get(pk=q["id"])
            good = real.options.get(is_correct=True).id
            bad = real.options.filter(is_correct=False).first().id
            self.post("api_answer", {"attempt_id": start["attempt_id"], "question_id": q["id"], "option_id": good if correct else bad})
        return self.post("api_finish", {"attempt_id": start["attempt_id"]}).json(), start


class SeedTests(Base):
    def test_100_levels_per_path(self):
        from .models import ProgrammingLanguage
        self.assertEqual(ProgrammingLanguage.objects.count(), 10)
        for lang in ProgrammingLanguage.objects.all():
            self.assertEqual(lang.levels.count(), 100)

    def test_every_question_has_four_options_one_correct(self):
        for q in Question.objects.all():
            self.assertEqual(q.options.count(), 4)
            self.assertEqual(q.options.filter(is_correct=True).count(), 1)


class PageTests(Base):
    def test_all_public_pages_render(self):
        for name in ["home", "about", "contact", "languages", "leaderboard", "login", "register", "password_reset"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertEqual(self.client.get("/languages/python/").status_code, 200)
        self.assertEqual(self.client.get("/quiz/python/1/").status_code, 200)
        self.assertEqual(self.client.get("/nope/").status_code, 404)

    def test_logged_in_pages_render(self):
        self.client.force_login(self.user)
        for name in ["dashboard", "profile", "home", "languages"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertEqual(self.client.get("/languages/python/?difficulty=easy&status=open&q=1").status_code, 200)

    def test_dashboard_requires_login(self):
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_search_empty_state(self):
        r = self.client.get(reverse("languages"), {"q": "zzzzzz"})
        self.assertContains(r, "Nothing matches")


class AuthTests(Base):
    def test_register_logs_in_and_creates_profile(self):
        r = self.client.post(reverse("register"), {"username": "newbie", "email": "newbie@example.com", "password1": "Str0ng-pass-99", "password2": "Str0ng-pass-99"})
        self.assertRedirects(r, reverse("dashboard"))
        self.assertTrue(User.objects.get(username="newbie").profile)


class QuizSecurityTests(Base):
    def test_correct_answer_not_in_start_payload_or_page(self):
        self.client.force_login(self.user)
        page = self.client.get("/quiz/python/1/").content.decode()
        self.assertNotIn("is_correct", page)
        level = LearningLevel.objects.get(language__slug="python", number=1)
        raw = self.post("api_start", {"level_id": level.id}).content.decode()
        self.assertNotIn("is_correct", raw)
        self.assertNotIn("correct_option", raw)

    def test_double_submit_awards_xp_once(self):
        self.client.force_login(self.user)
        level = LearningLevel.objects.get(language__slug="python", number=1)
        start = self.post("api_start", {"level_id": level.id}).json()
        q = Question.objects.get(pk=start["questions"][0]["id"])
        good = q.options.get(is_correct=True).id
        payload = {"attempt_id": start["attempt_id"], "question_id": q.id, "option_id": good}
        first = self.post("api_answer", payload).json()
        second = self.post("api_answer", payload).json()
        self.assertEqual(first["xp"], q.xp)
        self.assertEqual(AttemptAnswer.objects.filter(attempt_id=start["attempt_id"], question=q).count(), 1)
        self.assertEqual(second["correct"], first["correct"])
        done, _ = None, None
        res = self.post("api_finish", {"attempt_id": start["attempt_id"]}).json()
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.xp, q.xp)

    def test_replaying_level_gives_no_extra_xp(self):
        self.client.force_login(self.user)
        # Questions pay XP once each. Keep exactly one quiz worth of questions so both plays draw the same ones.
        level = LearningLevel.objects.get(language__slug="python", number=1)
        keep = list(level.questions.values_list("pk", flat=True)[:10])
        level.questions.exclude(pk__in=keep).delete()
        first, _ = self.play("python", 1)
        xp_after_first = User.objects.get(pk=self.user.pk).profile.xp
        second, _ = self.play("python", 1)
        self.assertGreater(first["xp"], 0)
        self.assertEqual(second["xp"], 0)
        self.assertEqual(User.objects.get(pk=self.user.pk).profile.xp, xp_after_first)

    def test_cannot_answer_someone_elses_attempt(self):
        self.client.force_login(self.user)
        level = LearningLevel.objects.get(language__slug="python", number=1)
        start = self.post("api_start", {"level_id": level.id}).json()
        other = User.objects.create_user("other", password="pw-12345-xyz")
        self.client.force_login(other)
        r = self.post("api_answer", {"attempt_id": start["attempt_id"], "question_id": start["questions"][0]["id"], "option_id": None})
        self.assertEqual(r.status_code, 404)

    def test_option_from_other_question_rejected(self):
        self.client.force_login(self.user)
        level = LearningLevel.objects.get(language__slug="python", number=1)
        start = self.post("api_start", {"level_id": level.id}).json()
        qid = start["questions"][0]["id"]
        foreign = Question.objects.exclude(pk=qid).first().options.first().id
        r = self.post("api_answer", {"attempt_id": start["attempt_id"], "question_id": qid, "option_id": foreign})
        self.assertEqual(r.status_code, 400)


class ProgressionTests(Base):
    def test_locked_until_previous_level_passed(self):
        self.client.force_login(self.user)
        level2 = LearningLevel.objects.get(language__slug="python", number=2)
        self.assertEqual(self.post("api_start", {"level_id": level2.id}).status_code, 403)
        failed, _ = self.play("python", 1, correct=False)
        self.assertFalse(failed["passed"])
        self.assertEqual(self.post("api_start", {"level_id": level2.id}).status_code, 403)
        passed, _ = self.play("python", 1, correct=True)
        self.assertTrue(passed["passed"])
        self.assertTrue(UserProgress.objects.get(user=self.user, level__number=1, level__language__slug="python").completed)
        self.assertEqual(self.post("api_start", {"level_id": level2.id}).status_code, 200)

    def test_first_quiz_achievement_and_streak(self):
        self.client.force_login(self.user)
        res, _ = self.play("python", 1)
        self.assertIn("first-quiz", [a for a in self.user.achievements.values_list("achievement__code", flat=True)])
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.streak, 1)

    def test_guest_can_play_level_one_only_and_saves_nothing(self):
        res, _ = self.play("python", 1)
        self.assertFalse(res["saved"])
        self.assertEqual(UserProgress.objects.count(), 0)
        level2 = LearningLevel.objects.get(language__slug="python", number=2)
        self.assertEqual(self.post("api_start", {"level_id": level2.id}).status_code, 403)

    def test_level_without_questions_returns_404(self):
        level = LearningLevel.objects.get(language__slug="c", number=1)
        level.questions.all().delete()
        self.client.force_login(self.user)
        self.assertEqual(self.post("api_start", {"level_id": level.id}).status_code, 404)


class LanguageSwitchTests(Base):
    def test_switch_saves_preference_and_keeps_progress(self):
        self.client.force_login(self.user)
        self.play("python", 1)
        r = self.post("api_lang", {"lang": "ta"})
        self.assertEqual(r.status_code, 200)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.language, "ta")
        self.assertTrue(UserProgress.objects.filter(user=self.user, completed=True).exists())
        page = self.client.get(reverse("home")).content.decode()
        self.assertIn("முகப்பு", page)

    def test_invalid_language_rejected(self):
        self.assertEqual(self.post("api_lang", {"lang": "fr"}).status_code, 400)

    def test_payload_has_all_three_languages_with_english_fallback(self):
        level = LearningLevel.objects.get(language__slug="python", number=1)
        start = self.post("api_start", {"level_id": level.id}).json()
        q = start["questions"][0]
        for l in ("en", "ta", "hi"):
            self.assertTrue(q["text"][l])
            self.assertTrue(all(o["text"][l] for o in q["options"]))  # code-only options fall back to English


class ImportTests(Base):
    def test_import_reports_errors_and_saves_valid_rows(self):
        good = {"language": "python", "level": 3, "text": {"en": "What does len('ab') return?"}, "explanation": {"en": "Length."},
                "options": [{"text": {"en": "2"}, "correct": True}, {"text": {"en": "1"}}, {"text": {"en": "3"}}, {"text": {"en": "0"}}]}
        bad = {"language": "python", "level": 3, "text": {"en": "Broken"}, "explanation": {"en": "x"}, "options": [{"text": {"en": "a"}}]}
        created, errors = import_questions(json.dumps([good, bad, good]), "json")
        self.assertEqual(created, 1)
        self.assertEqual(len(errors), 2)
        self.assertIn("Row 2", errors[0])
        self.assertIn("duplicate", errors[1])


class ContactTests(Base):
    def test_valid_message_saved(self):
        r = self.client.post(reverse("contact"), {"name": "A", "email": "a@example.com", "subject": "Hi", "message": "Hello there team"})
        self.assertRedirects(r, reverse("contact"))
        from .models import ContactMessage
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_honeypot_blocks_bots(self):
        self.client.post(reverse("contact"), {"name": "A", "email": "a@example.com", "subject": "Hi", "message": "Hello there team", "website": "http://spam"})
        from .models import ContactMessage
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_short_message_rejected(self):
        r = self.client.post(reverse("contact"), {"name": "A", "email": "a@example.com", "subject": "Hi", "message": "short"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "at least 10")



# ======================= regression tests for the QA-fix release =======================
import threading
from datetime import timedelta

from django.db import close_old_connections
from django.test import TransactionTestCase
from django.utils import timezone

from .models import ProgrammingLanguage, QuizAttempt, UserProfile


class ApiRobustnessTests(Base):
    """BUG-002 / BUG-026 / BUG-029: bad input must never produce HTTP 500."""

    def raw(self, name, body):
        return self.client.post(reverse(name), body, content_type="application/json")

    def test_non_object_json_bodies(self):
        for name in ("api_start", "api_answer", "api_finish", "api_lang", "api_theme", "api_intro"):
            for body in ("[]", "null", "123", '"x"', "not json", ""):
                self.assertLess(self.raw(name, body).status_code, 500, (name, body))

    def test_wrong_typed_ids(self):
        bad = ["abc", [1], {}, None, -1, 10 ** 30, 1.5, True]
        for v in bad:
            self.assertLess(self.post("api_start", {"level_id": v}).status_code, 500, v)
            self.assertLess(self.post("api_finish", {"attempt_id": v}).status_code, 500, v)
            self.assertLess(self.post("api_answer", {"attempt_id": v, "question_id": v, "option_id": v}).status_code, 500, v)

    def test_answer_with_bad_option_types_is_400_without_leaking_internals(self):
        level = LearningLevel.objects.get(language__slug="python", number=1)
        start = self.post("api_start", {"level_id": level.id}).json()
        for v in ("abc", [1], {}, 10 ** 30):
            r = self.post("api_answer", {"attempt_id": start["attempt_id"], "question_id": start["questions"][0]["id"], "option_id": v})
            self.assertEqual(r.status_code, 400)
            self.assertNotIn("Field", r.content.decode())

    def test_daily_and_favorite_validation(self):
        self.client.force_login(self.user)
        for v in ("abc", [1], {}, None):
            self.assertLess(self.post("api_daily", {"option_id": v}).status_code, 500)
        self.assertEqual(self.post("api_favorite", {"slug": ["x"]}).status_code, 400)

    def test_guest_api_calls_get_json_401(self):
        self.assertEqual(self.post("api_favorite", {"slug": "python"}).status_code, 401)
        self.assertEqual(self.post("api_daily", {"option_id": 1}).status_code, 401)

    def test_json_error_for_unknown_api_url(self):
        self.assertEqual(self.client.get("/api/nope/").json()["error"], "not_found")


class FinishAndXpTests(TransactionTestCase):
    """BUG-001 / BUG-003 / BUG-004 / BUG-023"""

    def setUp(self):
        call_command("seed", verbosity=0)
        self.user = User.objects.create_user("racer", password="pw-12345-xyz")
        self.level = LearningLevel.objects.get(language__slug="python", number=1)

    def answered_attempt(self, correct=True, user=None):
        attempt, qs = services.start_attempt(user or self.user, "", self.level)
        for q in qs:
            real = Question.objects.get(pk=q["id"])
            opt = real.options.get(is_correct=True) if correct else real.options.filter(is_correct=False).first()
            services.submit_answer(attempt, q["id"], opt.id)
        return attempt, qs

    def test_finish_twice_credits_once(self):
        attempt, qs = self.answered_attempt()
        a = services.finish_attempt(QuizAttempt.objects.get(pk=attempt.pk))
        b = services.finish_attempt(QuizAttempt.objects.get(pk=attempt.pk))
        expected = sum(Question.objects.get(pk=q["id"]).xp for q in qs)
        self.assertEqual(a["xp"], expected)
        self.assertEqual(b["xp"], expected)
        self.assertEqual(UserProfile.objects.get(user=self.user).xp, expected)
        self.assertEqual(UserProgress.objects.get(user=self.user).attempts, 1)

    def test_stale_attempt_object_cannot_double_credit(self):
        """Two requests loaded the attempt before either finished it (the original race)."""
        attempt, qs = self.answered_attempt()
        first_copy = QuizAttempt.objects.get(pk=attempt.pk)
        second_copy = QuizAttempt.objects.get(pk=attempt.pk)
        services.finish_attempt(first_copy)
        services.finish_attempt(second_copy)
        expected = sum(Question.objects.get(pk=q["id"]).xp for q in qs)
        self.assertEqual(UserProfile.objects.get(user=self.user).xp, expected)
        self.assertEqual(UserProgress.objects.get(user=self.user).attempts, 1)

    def test_parallel_threads_credit_once(self):
        attempt, qs = self.answered_attempt()
        errors = []

        def go():
            try:
                services.finish_attempt(QuizAttempt.objects.get(pk=attempt.pk))
            except Exception as exc:  # database is locked on SQLite is acceptable, double credit is not
                errors.append(exc)
            finally:
                close_old_connections()
        threads = [threading.Thread(target=go) for _ in range(6)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        services.finish_attempt(QuizAttempt.objects.get(pk=attempt.pk))
        expected = sum(Question.objects.get(pk=q["id"]).xp for q in qs)
        self.assertEqual(UserProfile.objects.get(user=self.user).xp, expected)

    def test_abandoned_attempt_does_not_use_up_xp(self):
        abandoned, qs = services.start_attempt(self.user, "", self.level)
        first = Question.objects.get(pk=qs[0]["id"])
        services.submit_answer(abandoned, first.id, first.options.get(is_correct=True).id)   # then the user leaves
        attempt, qs2 = self.answered_attempt()
        services.finish_attempt(QuizAttempt.objects.get(pk=attempt.pk))
        full = sum(Question.objects.get(pk=q["id"]).xp for q in qs2)
        self.assertEqual(UserProfile.objects.get(user=self.user).xp, full)

    def test_language_leaderboard_ignores_unfinished_attempts(self):
        self.answered_attempt()   # never finished
        r = self.client.get("/leaderboard/?lang=python")
        self.assertNotIn("racer", r.content.decode())

    def test_old_attempt_expires(self):
        attempt, qs = services.start_attempt(self.user, "", self.level)
        QuizAttempt.objects.filter(pk=attempt.pk).update(started_at=timezone.now() - timedelta(hours=3))
        with self.assertRaises(ValueError):
            services.submit_answer(QuizAttempt.objects.get(pk=attempt.pk), qs[0]["id"], None)


class LanguageActiveTests(Base):
    """BUG-016"""

    def test_inactive_language_is_not_playable(self):
        ProgrammingLanguage.objects.filter(slug="python").update(is_active=False)
        self.assertEqual(self.client.get("/quiz/python/1/").status_code, 404)
        level = LearningLevel.objects.get(language__slug="python", number=1)
        self.assertEqual(self.post("api_start", {"level_id": level.id}).status_code, 404)


class AuthHardeningTests(Base):
    """BUG-021 / BUG-022 / BUG-010 / BUG-011"""

    def test_login_lockout_after_repeated_failures(self):
        from django.core.cache import cache
        cache.clear()
        for _ in range(5):
            self.client.post(reverse("login"), {"username": "tester", "password": "wrong"})
        r = self.client.post(reverse("login"), {"username": "tester", "password": "pw-12345-xyz"})
        self.assertEqual(r.status_code, 429)
        cache.clear()
        self.assertEqual(self.client.post(reverse("login"), {"username": "tester", "password": "pw-12345-xyz"}).status_code, 302)

    def test_register_requires_unique_email_and_blocks_reserved_names(self):
        ok = {"username": "okname", "email": "a@example.com", "password1": "Str0ng-pass-99", "password2": "Str0ng-pass-99"}
        self.assertEqual(self.client.post(reverse("register"), ok).status_code, 302)
        self.client.post(reverse("logout"))
        dup = dict(ok, username="other", email="A@example.com")
        self.assertEqual(self.client.post(reverse("register"), dup).status_code, 200)
        self.assertFalse(User.objects.filter(username="other").exists())
        self.assertEqual(self.client.post(reverse("register"), dict(ok, username="support", email="b@example.com")).status_code, 200)
        self.assertEqual(self.client.post(reverse("register"), dict(ok, username="x", email="")).status_code, 200)

    def test_duplicate_username_is_a_form_error_not_a_crash(self):
        data = {"username": "tester", "email": "t2@example.com", "password1": "Str0ng-pass-99", "password2": "Str0ng-pass-99"}
        self.assertEqual(self.client.post(reverse("register"), data).status_code, 200)
        self.assertEqual(self.client.post(reverse("register"), dict(data, username="TESTER")).status_code, 200)

    def test_reset_complete_and_invalid_link_pages(self):
        self.assertIn("Password changed", self.client.get("/accounts/reset/done/").content.decode())
        self.assertIn("Check your email", self.client.get("/accounts/password_reset/done/").content.decode())
        bad = self.client.get("/accounts/reset/MQ/bad-token/").content.decode()
        self.assertIn("invalid or has expired", bad)
        self.assertNotIn("new_password1", bad)


class AdminImportTests(Base):
    """BUG-017 / BUG-018 / BUG-019"""

    def upload(self, user, data, name="q.json"):
        from django.core.files.uploadedfile import SimpleUploadedFile
        self.client.force_login(user)
        return self.client.post("/admin/quizzes/question/import/", {"file": SimpleUploadedFile(name, data)})

    def test_staff_without_permission_is_denied(self):
        staff = User.objects.create_user("plainstaff", password="x", is_staff=True)
        self.assertEqual(self.client.get("/admin/quizzes/question/import/").status_code, 302)
        self.client.force_login(staff)
        self.assertEqual(self.client.get("/admin/quizzes/question/import/").status_code, 403)

    def test_non_utf8_file_does_not_crash(self):
        admin = User.objects.create_superuser("boss", "b@example.com", "x")
        r = self.upload(admin, "language,level\nபைதான்,1".encode("utf-16"), "q.csv")
        self.assertEqual(r.status_code, 200)

    def test_xp_range_validated(self):
        row = {"language": "python", "level": 5, "text": {"en": "XP range?"}, "explanation": {"en": "x"}, "xp": 70000,
               "options": [{"text": {"en": "a"}, "correct": True}, {"text": {"en": "b"}}, {"text": {"en": "c"}}, {"text": {"en": "d"}}]}
        created, errors = import_questions(json.dumps([row]))
        self.assertEqual((created, len(errors)), (0, 1))


class UiAndConfigTests(Base):
    """BUG-005 / BUG-009 / BUG-013..015 / BUG-027 / BUG-028 / CFG-*"""

    def test_tab_titles_are_plain_text(self):
        for url in ("/about/", "/languages/", "/leaderboard/", "/contact/"):
            html = self.client.get(url).content.decode()
            title = html.split("<title>")[1].split("</title>")[0]
            self.assertNotIn("<", title, url)

    def test_hidden_attribute_css_rule_present(self):
        css = open("static/css/style.css", encoding="utf-8").read()
        self.assertIn("[hidden] { display: none !important; }", css)

    def test_security_headers(self):
        r = self.client.get("/")
        self.assertIn("default-src 'self'", r.headers["Content-Security-Policy"])
        self.client.force_login(self.user)
        self.assertIn("no-store", self.client.get("/dashboard/").headers["Cache-Control"])

    def test_forms_follow_ui_language(self):
        self.client.cookies["cf_lang"] = "ta"
        html = self.client.get(reverse("register")).content.decode()
        html = html.split('<form method="post"')[1].split("</form>")[0]   # the form only (the page also embeds all UI strings as JSON)
        self.assertNotIn("Password confirmation", html)
        self.assertNotIn("Enter the same password", html)
        self.assertIn("கடவுச்சொல்", html)

    def test_no_hardcoded_english_in_key_templates(self):
        for f, needle in (("templates/base.html", ">Skip to content<"), ("templates/levels.html", ">Done</option>"),
                          ("templates/home.html", "Sample learner ·")):
            self.assertNotIn(needle, open(f, encoding="utf-8").read())

    def test_settings_are_safe_by_default(self):
        import subprocess, sys
        code = "import os;os.environ.pop('DJANGO_DEBUG',None);os.environ.pop('DJANGO_SECRET_KEY',None);os.environ['DJANGO_SETTINGS_MODULE']='config.settings';import django;from django.conf import settings;settings.DEBUG"
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertIn("DJANGO_SECRET_KEY", r.stderr)

    def test_avatar_size_limit(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        self.client.force_login(self.user)
        big = SimpleUploadedFile("big.png", b"\x89PNG" + b"0" * (3 * 1024 * 1024), "image/png")
        r = self.client.post(reverse("profile"), {"language": "en", "theme": "dark", "avatar": big})
        self.assertEqual(r.status_code, 200)


class DailyTests(Base):
    """BUG-020"""

    def test_played_state_is_rendered_after_reload(self):
        self.client.force_login(self.user)
        daily = services.get_daily()
        right = daily.question.options.get(is_correct=True).id
        self.assertEqual(self.post("api_daily", {"option_id": right}).json()["bonus"], daily.bonus_xp)
        html = self.client.get("/").content.decode()
        self.assertIn("already played", html)
        self.assertIn("disabled", html.split('id="daily-options"')[1][:900])


class AdminLoginThrottleTests(Base):
    def test_admin_login_locks_after_repeated_failures(self):
        from django.core.cache import cache
        cache.clear()
        for _ in range(5):
            self.client.post("/admin/login/", {"username": "boss", "password": "nope", "next": "/admin/"})
        r = self.client.post("/admin/login/", {"username": "boss", "password": "nope", "next": "/admin/"})
        self.assertEqual(r.status_code, 429)
        cache.clear()


class FinishEndpointIsIdempotentTests(Base):
    def test_finish_endpoint_twice_returns_same_result(self):
        self.client.force_login(self.user)
        res, start = self.play("python", 1)
        again = self.post("api_finish", {"attempt_id": start["attempt_id"]}).json()
        self.assertEqual(res["xp"], again["xp"])
        self.assertEqual(res["score"], again["score"])
