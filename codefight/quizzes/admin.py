from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.forms.models import BaseInlineFormSet
from django.shortcuts import redirect, render
from django.urls import path

from .importer import import_questions
from .models import (Achievement, AnswerOption, ContactMessage, DailyChallenge, LearningLevel, ProgrammingLanguage,
                     Question, QuizAttempt, UserAchievement, UserProfile, UserProgress)


class OptionFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        live = [f for f in self.forms if f.cleaned_data and not f.cleaned_data.get("DELETE")]
        if len(live) != 4:
            raise forms.ValidationError("Each question needs exactly 4 answer options.")
        if sum(1 for f in live if f.cleaned_data.get("is_correct")) != 1:
            raise forms.ValidationError("Mark exactly one option as correct.")


class OptionInline(admin.TabularInline):
    model = AnswerOption
    formset = OptionFormSet
    extra = 4
    max_num = 4
    fields = ("text_en", "text_ta", "text_hi", "is_correct", "order")


class UploadForm(forms.Form):
    file = forms.FileField(help_text="JSON or CSV (see README for the format)")


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("id", "text_en", "level", "kind", "difficulty", "xp")
    list_filter = ("level__language", "kind", "difficulty")
    search_fields = ("text_en", "text_ta", "text_hi", "topic")
    inlines = [OptionInline]
    change_list_template = "admin/quizzes/question/change_list.html"

    def get_urls(self):
        return [path("import/", self.admin_site.admin_view(self.import_view), name="quizzes_question_import")] + super().get_urls()

    def import_view(self, request):
        if not self.has_add_permission(request):
            raise PermissionDenied
        form = UploadForm(request.POST or None, request.FILES or None)
        report = None
        if request.method == "POST" and form.is_valid():
            f = form.cleaned_data["file"]
            fmt = "csv" if f.name.lower().endswith(".csv") else "json"
            if f.size > 2 * 1024 * 1024:
                text = None
                report = {"created": 0, "errors": ["File is larger than 2 MB. Split it into smaller files."]}
            else:
                raw = f.read()
                text = None
                for enc in ("utf-8-sig", "utf-16", "cp1252"):
                    try:
                        text = raw.decode(enc)
                        break
                    except UnicodeError:
                        continue
                if text is None:
                    report = {"created": 0, "errors": ["Could not read the file. Save it as UTF-8 and try again."]}
            if text is not None:
                created, errors = import_questions(text, fmt)
                report = {"created": created, "errors": errors}
            created = report["created"]
            if created:
                messages.success(request, f"Imported {created} question(s).")
        ctx = {**self.admin_site.each_context(request), "form": form, "report": report,
               "title": "Import questions", "opts": self.model._meta}
        return render(request, "admin/quizzes/question/import.html", ctx)


@admin.register(ProgrammingLanguage)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "theme", "order", "is_active", "views")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(LearningLevel)
class LevelAdmin(admin.ModelAdmin):
    list_display = ("language", "number", "title_en", "difficulty", "pass_percent", "seconds_per_question")
    list_filter = ("language", "difficulty")
    search_fields = ("title_en",)


@admin.register(UserProfile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "xp", "streak", "language")


@admin.register(UserProgress)
class ProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "level", "best_accuracy", "attempts", "completed")
    list_filter = ("completed", "level__language")


admin.site.register(Achievement)
admin.site.register(UserAchievement)
admin.site.register(DailyChallenge)
admin.site.register(QuizAttempt)


@admin.register(ContactMessage)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("subject", "name", "email", "created_at", "handled")
    list_filter = ("handled",)
    readonly_fields = ("name", "email", "subject", "message", "ip", "created_at")
