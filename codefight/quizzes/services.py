import random
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, F
from django.utils import timezone

from .models import (UserProfile, Achievement, AnswerOption, AttemptAnswer, DailyChallenge, DailyChallengeEntry,
                     LearningLevel, Question, QuizAttempt, UserAchievement, UserProgress)

QUESTIONS_PER_ATTEMPT = 10
ATTEMPT_MAX_AGE = timedelta(hours=2)   # an attempt older than this can no longer be answered
LANGS = ("en", "ta", "hi")


def completed_numbers(user, language):
    if not user or not user.is_authenticated:
        return set()
    return set(UserProgress.objects.filter(user=user, level__language=language, completed=True)
               .values_list("level__number", flat=True))


def is_unlocked(user, level):
    if level.number == 1:
        return True
    if not user or not user.is_authenticated:
        return False
    return (level.number - 1) in completed_numbers(user, level.language)


def trio(obj, field):
    return {l: obj.tr(field, l) for l in LANGS}


def question_payload(question):
    """Everything the browser needs EXCEPT which option is correct."""
    options = list(question.options.all())
    random.shuffle(options)
    return {
        "id": question.id,
        "kind": question.kind,
        "code": question.code,
        "text": trio(question, "text"),
        "hint": trio(question, "hint"),
        "options": [{"id": o.id, "text": trio(o, "text")} for o in options],
    }


@transaction.atomic
def start_attempt(user, session_key, level):
    ids = list(level.questions.values_list("id", flat=True))
    random.shuffle(ids)
    ids = ids[:QUESTIONS_PER_ATTEMPT]
    attempt = QuizAttempt.objects.create(
        user=user if user and user.is_authenticated else None,
        session_key=session_key, level=level, question_ids=ids, total=len(ids))
    questions = {q.id: q for q in Question.objects.filter(id__in=ids).prefetch_related("options")}
    return attempt, [question_payload(questions[i]) for i in ids]


def _result_payload(answer, question):
    correct = question.options.filter(is_correct=True).first()
    return {
        "correct": answer.is_correct,
        "correct_option_id": correct.id if correct else None,
        "xp": answer.xp_awarded,
        "explanation": trio(question, "explanation"),
    }


def submit_answer(attempt, question_id, option_id):
    """Idempotent: a second submit for the same question returns the first result."""
    if attempt.finished_at:
        raise ValueError("finished")
    if timezone.now() - attempt.started_at > ATTEMPT_MAX_AGE:
        raise ValueError("expired")
    if question_id not in attempt.question_ids:
        raise ValueError("question not in attempt")
    question = Question.objects.get(pk=question_id)
    existing = AttemptAnswer.objects.filter(attempt=attempt, question=question).first()
    if existing:
        return _result_payload(existing, question), False
    option = None
    if option_id is not None:
        option = AnswerOption.objects.filter(pk=option_id, question=question).first()
        if option is None:
            raise ValueError("option does not belong to question")
    is_correct = bool(option and option.is_correct)
    xp = 0
    if is_correct and attempt.user_id:
        already_paid = AttemptAnswer.objects.filter(
            attempt__user_id=attempt.user_id, attempt__finished_at__isnull=False,
            question=question, xp_awarded__gt=0).exists()
        xp = 0 if already_paid else question.xp
    try:
        with transaction.atomic():
            answer = AttemptAnswer.objects.create(
                attempt=attempt, question=question, option=option, is_correct=is_correct, xp_awarded=xp)
    except IntegrityError:  # double click / race: first write wins, nothing extra is awarded
        answer = AttemptAnswer.objects.get(attempt=attempt, question=question)
    return _result_payload(answer, question), True


def update_streak(profile):
    today = timezone.localdate()
    if profile.last_active == today:
        return
    profile.streak = profile.streak + 1 if profile.last_active == today - timedelta(days=1) else 1
    profile.last_active = today


def _result(attempt, level, passed_flag=None):
    passed = bool(attempt.total and attempt.accuracy >= level.pass_percent)
    next_level = LearningLevel.objects.filter(language=level.language, number=level.number + 1).first()
    return {
        "score": attempt.score, "total": attempt.total, "accuracy": attempt.accuracy,
        "xp": attempt.xp_earned, "seconds": attempt.seconds_taken, "passed": passed,
        "saved": bool(attempt.user_id),
        "next_url": f"/quiz/{level.language.slug}/{next_level.number}/" if passed and next_level and attempt.user_id else "",
        "back_url": f"/languages/{level.language.slug}/",
        "achievements": [],
    }


def finish_attempt(attempt):
    """Finish exactly once, even when many requests arrive together.

    The attempt row is claimed with one conditional UPDATE (finished_at IS NULL). Only the request
    that wins the claim credits XP / progress; every other request just returns the stored result.
    XP is paid once per user per question, counted only over FINISHED attempts, so an abandoned
    attempt never uses up the reward."""
    level = attempt.level
    claimed = False
    with transaction.atomic():
        if not attempt.finished_at:
            answers = list(attempt.answers.select_related("question"))
            paid_before = set()
            if attempt.user_id:
                paid_before = set(AttemptAnswer.objects.filter(
                    attempt__user_id=attempt.user_id, attempt__finished_at__isnull=False, xp_awarded__gt=0)
                    .values_list("question_id", flat=True))
            score, xp = 0, 0
            fixes = []
            for a in answers:
                if a.is_correct:
                    score += 1
                due = a.question.xp if (a.is_correct and attempt.user_id and a.question_id not in paid_before) else 0
                if due != a.xp_awarded:
                    fixes.append((a.pk, due))
                xp += due
            now = timezone.now()
            seconds = int((now - attempt.started_at).total_seconds())
            claimed = bool(QuizAttempt.objects.filter(pk=attempt.pk, finished_at__isnull=True).update(
                finished_at=now, score=score, xp_earned=xp, seconds_taken=seconds))
            if claimed:
                for pk, due in fixes:
                    AttemptAnswer.objects.filter(pk=pk).update(xp_awarded=due)
                if attempt.user_id:
                    update_streak_for(attempt.user_id)
                    UserProfile.objects.filter(user_id=attempt.user_id).update(xp=F("xp") + xp)
                    prog, _ = UserProgress.objects.get_or_create(user_id=attempt.user_id, level=level)
                    acc = round(100 * score / attempt.total) if attempt.total else 0
                    UserProgress.objects.filter(pk=prog.pk).update(
                        attempts=F("attempts") + 1, best_score=max(prog.best_score, score),
                        best_accuracy=max(prog.best_accuracy, acc),
                        completed=prog.completed or bool(attempt.total and acc >= level.pass_percent))
    attempt.refresh_from_db()
    out = _result(attempt, level)
    out["achievements"] = award_achievements(attempt.user) if (claimed and attempt.user_id) else []
    return out


def update_streak_for(user_id):
    profile = UserProfile.objects.get(user_id=user_id)
    before = (profile.streak, profile.last_active)
    update_streak(profile)
    if (profile.streak, profile.last_active) != before:
        UserProfile.objects.filter(pk=profile.pk).update(streak=profile.streak, last_active=profile.last_active)


def award_achievements(user):
    profile = user.profile
    finished = user.attempts.filter(finished_at__isnull=False)
    completed = UserProgress.objects.filter(user=user, completed=True).count()
    checks = {
        "first-quiz": finished.exists(),
        "perfect-score": any(a.total and a.score == a.total for a in finished.order_by("-finished_at")[:50]),
        "levels-10": completed >= 10,
        "levels-50": completed >= 50,
        "coding-champion": profile.xp >= 1500,
        "streak-7": profile.streak >= 7,
    }
    earned = []
    have = set(UserAchievement.objects.filter(user=user).values_list("achievement__code", flat=True))
    for code, ok in checks.items():
        if ok and code not in have:
            ach = Achievement.objects.filter(code=code).first()
            if ach:
                UserAchievement.objects.create(user=user, achievement=ach)
                earned.append({"icon": ach.icon, "name": trio(ach, "name")})
    return earned


def get_daily():
    today = timezone.localdate()
    daily = DailyChallenge.objects.filter(date=today).select_related("question").first()
    if daily:
        return daily
    ids = list(Question.objects.filter(level__language__is_active=True).values_list("id", flat=True))
    if not ids:
        return None
    try:
        with transaction.atomic():
            return DailyChallenge.objects.create(date=today, question_id=random.choice(ids))
    except IntegrityError:   # two visitors created it at the same moment
        return DailyChallenge.objects.filter(date=today).select_related("question").first()


@transaction.atomic
def answer_daily(user, option_id):
    daily = get_daily()
    if not daily:
        raise ValueError("no challenge")
    option = AnswerOption.objects.filter(pk=option_id, question=daily.question).first()
    if option is None:
        raise ValueError("bad option")
    entry, created = DailyChallengeEntry.objects.get_or_create(
        user=user, challenge=daily, defaults={"is_correct": option.is_correct})
    bonus = 0
    if created:
        update_streak_for(user.pk)
        if entry.is_correct:
            bonus = daily.bonus_xp
            UserProfile.objects.filter(user=user).update(xp=F("xp") + bonus)
    correct = daily.question.options.filter(is_correct=True).first()
    return {"correct": entry.is_correct, "correct_option_id": correct.id, "bonus": bonus,
            "already_played": not created, "explanation": trio(daily.question, "explanation")}


def weekly_activity(user):
    today = timezone.localdate()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    counts = {d: 0 for d in days}
    for a in user.attempts.filter(finished_at__date__gte=days[0]):
        d = timezone.localtime(a.finished_at).date()
        if d in counts:
            counts[d] += 1
    return {"labels": [d.strftime("%a") for d in days], "values": list(counts.values())}
