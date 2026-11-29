import json

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db import transaction
from django.db.models import Avg, Count, F, Q, Sum
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.html import escape
from django.views.decorators.http import require_POST
from django.utils import timezone

from . import services
from .context import VALID_LANGS, current_lang
from .forms import ContactForm, ProfileForm, RegisterForm
from .i18n import UI
from .security import api_login_required, client_ip
from .models import (Achievement, AttemptAnswer, ContactMessage, Favorite, LearningLevel, ProgrammingLanguage,
                     Question, QuizAttempt, UserAchievement, UserProfile, UserProgress)


def tmsg(request, key):
    return UI[key][("en", "ta", "hi").index(current_lang(request))] or UI[key][0]


# ---------- pages ----------

def home(request):
    langs = ProgrammingLanguage.objects.filter(is_active=True)
    daily = services.get_daily()
    daily_played = None
    daily_correct_id = None
    if daily and request.user.is_authenticated:
        daily_played = daily.dailychallengeentry_set.filter(user=request.user).first()
        if daily_played:
            correct = daily.question.options.filter(is_correct=True).first()
            daily_correct_id = correct.id if correct else None
    ctx = {
        "languages": langs,
        "stats": {"levels": LearningLevel.objects.count(), "languages": langs.count(),
                  "questions": Question.objects.count()},
        "daily": daily, "daily_played": daily_played, "daily_correct_id": daily_correct_id,
        "daily_options": list(daily.question.options.order_by("?")) if daily else [],
        "top": UserProfile.objects.select_related("user").filter(xp__gt=0).order_by("-xp")[:5],
        "achievements": Achievement.objects.all(),
    }
    if request.user.is_authenticated:
        ctx["done"] = UserProgress.objects.filter(user=request.user, completed=True).count()
        ctx["total_levels"] = ctx["stats"]["levels"]
    return render(request, "home.html", ctx)


def about(request):
    return render(request, "about.html", {"languages": ProgrammingLanguage.objects.filter(is_active=True)})


def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST":
        ip = client_ip(request)
        key = f"contact:{ip}"
        count = cache.get(key, 0)
        if count >= 5:
            messages.error(request, tmsg(request, "c_rate"))
        elif form.is_valid():
            msg = form.save(commit=False)
            msg.ip = ip or None
            msg.save()
            cache.set(key, count + 1, 3600)
            messages.success(request, UI["c_ok"][("en", "ta", "hi").index(current_lang(request))])
            return redirect("contact")
        else:
            messages.error(request, tmsg(request, "c_fix"))
    return render(request, "contact.html", {"form": form})


def languages(request):
    qs = ProgrammingLanguage.objects.filter(is_active=True)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description_en__icontains=q) |
                       Q(levels__title_en__icontains=q)).distinct()
    favs = set()
    if request.user.is_authenticated:
        favs = set(Favorite.objects.filter(user=request.user).values_list("language_id", flat=True))
        if request.GET.get("fav"):
            qs = qs.filter(id__in=favs)
    sort = request.GET.get("sort", "name")
    if sort == "popular":
        qs = qs.order_by("-views")
    items = []
    done_by_lang = {}
    if request.user.is_authenticated:
        done_by_lang = dict(UserProgress.objects.filter(user=request.user, completed=True)
                            .values_list("level__language_id").annotate(n=Count("id")))
    for lang in qs:
        done = done_by_lang.get(lang.id, 0)
        items.append({"obj": lang, "done": done, "fav": lang.id in favs})
    if sort == "progress":
        items.sort(key=lambda i: -i["done"])
    recent_slugs = request.session.get("recent_langs", [])
    by_slug = {l.slug: l for l in ProgrammingLanguage.objects.filter(slug__in=recent_slugs, is_active=True)}
    recent = [by_slug[s] for s in recent_slugs if s in by_slug]
    return render(request, "languages.html", {"items": items, "q": q, "sort": sort,
                                              "only_fav": bool(request.GET.get("fav")), "recent": recent})


def language_detail(request, slug):
    lang = get_object_or_404(ProgrammingLanguage, slug=slug, is_active=True)
    seen = request.session.get("viewed_langs", [])
    if slug not in seen:   # count one view per visitor session, atomically
        ProgrammingLanguage.objects.filter(pk=lang.pk).update(views=F("views") + 1)
        request.session["viewed_langs"] = (seen + [slug])[-30:]
    recent = [s for s in request.session.get("recent_langs", []) if s != slug]
    request.session["recent_langs"] = ([slug] + recent)[:5]

    done_nums = services.completed_numbers(request.user, lang)
    progress = {}
    if request.user.is_authenticated:
        progress = {p.level_id: p for p in UserProgress.objects.filter(user=request.user, level__language=lang)}
    qs = lang.levels.annotate(qcount=Count("questions"))
    q = request.GET.get("q", "").strip()
    diff = request.GET.get("difficulty", "")
    status = request.GET.get("status", "")
    if q:
        qs = qs.filter(Q(title_en__icontains=q) | Q(number__iexact=q) if q.isdigit() else Q(title_en__icontains=q))
    if diff in ("easy", "medium", "hard"):
        qs = qs.filter(difficulty=diff)
    rows = []
    for lvl in qs:
        unlocked = lvl.number == 1 or (lvl.number - 1) in done_nums
        p = progress.get(lvl.id)
        state = "completed" if lvl.number in done_nums else "locked" if not unlocked else "open"
        if status and status != state:
            continue
        rows.append({"obj": lvl, "unlocked": unlocked, "state": state,
                     "pct": p.best_accuracy if p else 0, "best": p.best_score if p else 0})
    is_fav = request.user.is_authenticated and Favorite.objects.filter(user=request.user, language=lang).exists()
    return render(request, "levels.html", {
        "lang_obj": lang, "rows": rows, "q": q, "diff": diff, "status": status,
        "done_count": len(done_nums), "is_fav": is_fav})


def quiz(request, slug, number):
    level = get_object_or_404(LearningLevel.objects.select_related("language"),
                              language__slug=slug, language__is_active=True, number=number)
    if not services.is_unlocked(request.user, level):
        messages.error(request, tmsg(request, "locked_msg"))
        return redirect("language_detail", slug=slug)
    return render(request, "quiz.html", {"level": level, "lang_obj": level.language,
                                         "qcount": min(level.questions.count(), services.QUESTIONS_PER_ATTEMPT)})


@login_required
def dashboard(request):
    user = request.user
    profile = user.profile
    finished = user.attempts.filter(finished_at__isnull=False)
    progress = UserProgress.objects.filter(user=user, completed=True)
    done_map = dict(progress.values_list("level__language_id").annotate(n=Count("id")))
    by_lang = [{"obj": lang, "done": done_map.get(lang.id, 0)} for lang in ProgrammingLanguage.objects.filter(is_active=True)]
    last = finished.select_related("level__language").first()
    recommended = None
    if last:
        lang = last.level.language
        done = services.completed_numbers(user, lang)
        nxt = lang.levels.filter(questions__isnull=False).exclude(number__in=done).order_by("number").first()
        if nxt and services.is_unlocked(user, nxt):
            recommended = nxt
    if not recommended:
        recommended = LearningLevel.objects.filter(number=1, questions__isnull=False).select_related("language").first()
    done_level_ids = set(progress.values_list("level_id", flat=True))
    unfinished = (user.attempts.filter(finished_at__isnull=True, started_at__gte=timezone.now() - services.ATTEMPT_MAX_AGE,
                                       level__language__is_active=True)
                  .exclude(level_id__in=done_level_ids).select_related("level__language")
                  .order_by("-started_at").first())
    accuracy_values = [a.accuracy for a in finished[:50]]
    ctx = {
        "profile": profile, "attempts_count": finished.count(), "levels_done": progress.count(),
        "avg_accuracy": round(sum(accuracy_values) / len(accuracy_values)) if accuracy_values else 0,
        "recent": finished.select_related("level__language")[:5], "by_lang": by_lang,
        "recommended": recommended, "unfinished": unfinished,
        "badges": UserAchievement.objects.filter(user=user).select_related("achievement"),
        "weekly": services.weekly_activity(user),
        "by_lang_json": {"labels": [b["obj"].name for b in by_lang], "values": [b["done"] for b in by_lang]},
    }
    return render(request, "dashboard.html", ctx)


def leaderboard(request):
    slug = request.GET.get("lang", "")
    langs = ProgrammingLanguage.objects.filter(is_active=True)
    if slug:
        rows = list(AttemptAnswer.objects.filter(attempt__user__isnull=False, attempt__finished_at__isnull=False,
                                              attempt__level__language__slug=slug, attempt__level__language__is_active=True)
                    .values("attempt__user__username").annotate(xp=Sum("xp_awarded")).filter(xp__gt=0)
                    .order_by("-xp", "attempt__user__username")[:50])
        rows = [{"name": r["attempt__user__username"], "xp": r["xp"]} for r in rows]
    else:
        rows = [{"name": p.user.get_username(), "xp": p.xp, "rank": p.rank}
                for p in UserProfile.objects.select_related("user").filter(xp__gt=0).order_by("-xp", "user__username")[:50]]
    rows = [dict(r, pos=i) for i, r in enumerate(rows, 1)]
    return render(request, "leaderboard.html", {"rows": rows, "langs": langs, "slug": slug})


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        profile = user.profile
        profile.language = current_lang(request)
        profile.theme = request.COOKIES.get("cf_theme", "dark") if request.COOKIES.get("cf_theme") in ("dark", "light") else "dark"
        profile.save()
        login(request, user)
        return redirect("dashboard")
    return render(request, "registration/register.html", {"form": form})


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, request.FILES or None, instance=request.user.profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, UI["saved"][("en", "ta", "hi").index(request.user.profile.language)])
        return redirect("profile")
    badges = UserAchievement.objects.filter(user=request.user).select_related("achievement")
    return render(request, "profile.html", {"form": form, "badges": badges})


def error_404(request, exception=None):
    if request.path.startswith("/api/"):
        return JsonResponse({"error": "not_found"}, status=404)
    return render(request, "404.html", status=404)


def error_500(request):
    if request.path.startswith("/api/"):
        return JsonResponse({"error": "server_error"}, status=500)
    return render(request, "500.html", status=500)


# ---------- JSON API ----------

def _body(request):
    """Request body as a dict. Anything else (list, null, text, bad JSON) becomes {}."""
    try:
        data = json.loads(request.body or "{}")
    except (ValueError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _int(value):
    """Strict integer id or None (rejects bool, floats, lists, dicts, huge numbers, text)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if 0 < value < 2**31 else None
    if isinstance(value, str) and value.isdigit() and len(value) < 10:
        return int(value)
    return None


def _bad(code="bad_request", status=400):
    return JsonResponse({"error": code}, status=status)


def _own_attempt(request, attempt_id):
    attempt_id = _int(attempt_id)
    attempt = QuizAttempt.objects.select_related("level__language", "user").filter(pk=attempt_id).first() if attempt_id else None
    if not attempt:
        raise Http404
    if attempt.user_id:
        if attempt.user_id != request.user.id:
            raise Http404
    elif not request.session.session_key or attempt.session_key != request.session.session_key:
        raise Http404
    return attempt


@require_POST
def api_start(request):
    level_id = _int(_body(request).get("level_id"))
    level = LearningLevel.objects.select_related("language").filter(pk=level_id, language__is_active=True).first() if level_id else None
    if level is None:
        return _bad("not_found", 404)
    if not services.is_unlocked(request.user, level):
        return JsonResponse({"error": "locked"}, status=403)
    if not level.questions.exists():
        return JsonResponse({"error": "no_questions"}, status=404)
    if not request.session.session_key:
        request.session.save()
    attempt, questions = services.start_attempt(request.user, request.session.session_key, level)
    return JsonResponse({"attempt_id": attempt.id, "questions": questions,
                         "seconds_per_question": level.seconds_per_question})


@require_POST
def api_answer(request):
    data = _body(request)
    try:
        attempt = _own_attempt(request, data.get("attempt_id"))
    except Http404:
        return _bad("attempt_not_found", 404)
    question_id = _int(data.get("question_id"))
    raw_option = data.get("option_id")
    option_id = None if raw_option is None else _int(raw_option)
    if question_id is None or (raw_option is not None and option_id is None):
        return _bad("bad_request")
    try:
        result, _ = services.submit_answer(attempt, question_id, option_id)
    except ValueError as exc:
        code = str(exc)
        return _bad(code if code in ("finished", "expired") else "bad_request")
    return JsonResponse(result)


@require_POST
def api_finish(request):
    try:
        attempt = _own_attempt(request, _body(request).get("attempt_id"))
    except Http404:
        return _bad("attempt_not_found", 404)
    import time
    from django.db import OperationalError
    for wait in (0.1, 0.25, 0.5, 1.0):   # SQLite may report "database is locked" while another request finishes the same attempt
        try:
            return JsonResponse(services.finish_attempt(attempt))
        except OperationalError:
            time.sleep(wait)
            attempt = QuizAttempt.objects.select_related("level__language", "user").get(pk=attempt.pk)
    return _bad("busy", 503)


@require_POST
def api_lang(request):
    lang = _body(request).get("lang")
    if not isinstance(lang, str) or lang not in VALID_LANGS:
        return _bad("bad_language")
    if request.user.is_authenticated:
        UserProfile.objects.filter(user=request.user).update(language=lang)
    return JsonResponse({"ok": True})


@require_POST
def api_theme(request):
    theme = _body(request).get("theme")
    if not isinstance(theme, str) or theme not in ("dark", "light"):
        return _bad("bad_theme")
    if request.user.is_authenticated:
        UserProfile.objects.filter(user=request.user).update(theme=theme)
    return JsonResponse({"ok": True})


@require_POST
def api_intro(request):
    if request.user.is_authenticated:
        UserProfile.objects.filter(user=request.user).update(skip_intro=bool(_body(request).get("skip")))
    return JsonResponse({"ok": True})


@require_POST
@api_login_required
def api_favorite(request):
    slug = _body(request).get("slug")
    if not isinstance(slug, str):
        return _bad("bad_request")
    lang = get_object_or_404(ProgrammingLanguage, slug=slug)
    fav, created = Favorite.objects.get_or_create(user=request.user, language=lang)
    if not created:
        fav.delete()
    return JsonResponse({"favorite": created})


@require_POST
@api_login_required
def api_daily(request):
    option_id = _int(_body(request).get("option_id"))
    if option_id is None:
        return _bad("bad_request")
    try:
        return JsonResponse(services.answer_daily(request.user, option_id))
    except ValueError:
        return _bad("bad_request")
