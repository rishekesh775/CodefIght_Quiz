from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

LANG_CHOICES = [("en", "English"), ("ta", "தமிழ்"), ("hi", "हिन्दी")]
THEME_KEYS = ["python", "c", "cpp", "java", "javascript", "web", "sql", "dsa", "django", "react"]
RANKS = [(0, "Rookie"), (200, "Coder"), (600, "Fighter"), (1500, "Champion"), (3500, "Legend")]


class Localized(models.Model):
    """Helper: pick a field in the requested language with English fallback."""

    class Meta:
        abstract = True

    def tr(self, field, lang="en"):
        return getattr(self, f"{field}_{lang}", "") or getattr(self, f"{field}_en", "")


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    avatar = models.ImageField(upload_to="avatars/", blank=True)
    language = models.CharField(max_length=2, choices=LANG_CHOICES, default="en")
    theme = models.CharField(max_length=5, choices=[("dark", "Dark"), ("light", "Light")], default="dark")
    xp = models.PositiveIntegerField(default=0)
    streak = models.PositiveIntegerField(default=0)
    last_active = models.DateField(null=True, blank=True)
    skip_intro = models.BooleanField(default=False)

    def __str__(self):
        return self.user.get_username()

    @property
    def rank(self):
        name = RANKS[0][1]
        for threshold, label in RANKS:
            if self.xp >= threshold:
                name = label
        return name


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)


class ProgrammingLanguage(Localized):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=60)
    theme = models.CharField(max_length=12, default="python", help_text="Animation theme key")
    color = models.CharField(max_length=7, default="#8b5cf6")
    description_en = models.TextField()
    description_ta = models.TextField(blank=True)
    description_hi = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    views = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class LearningLevel(Localized):
    language = models.ForeignKey(ProgrammingLanguage, on_delete=models.CASCADE, related_name="levels")
    number = models.PositiveSmallIntegerField()
    title_en = models.CharField(max_length=120)
    title_ta = models.CharField(max_length=120, blank=True)
    title_hi = models.CharField(max_length=120, blank=True)
    difficulty = models.CharField(max_length=12, choices=[("easy", "Beginner"), ("medium", "Intermediate"), ("hard", "Advanced")], default="easy")
    pass_percent = models.PositiveSmallIntegerField(default=60)
    seconds_per_question = models.PositiveSmallIntegerField(default=30)

    class Meta:
        ordering = ["language", "number"]
        unique_together = [("language", "number")]

    def clean(self):
        if not 1 <= self.number <= 100:
            raise ValidationError("Level number must be between 1 and 100.")

    def __str__(self):
        return f"{self.language.name} - Level {self.number}"


class Question(Localized):
    KINDS = [("concept", "Concept"), ("output", "Predict the output"), ("debug", "Find the bug"),
             ("syntax", "Syntax"), ("scenario", "Practical scenario")]
    level = models.ForeignKey(LearningLevel, on_delete=models.CASCADE, related_name="questions")
    topic = models.CharField(max_length=80, blank=True)
    kind = models.CharField(max_length=10, choices=KINDS, default="concept")
    difficulty = models.CharField(max_length=12, choices=LearningLevel._meta.get_field("difficulty").choices, default="easy")
    code = models.TextField(blank=True, help_text="Optional code snippet shown under the question")
    text_en = models.TextField()
    text_ta = models.TextField(blank=True)
    text_hi = models.TextField(blank=True)
    hint_en = models.CharField(max_length=255, blank=True)
    hint_ta = models.CharField(max_length=255, blank=True)
    hint_hi = models.CharField(max_length=255, blank=True)
    explanation_en = models.TextField()
    explanation_ta = models.TextField(blank=True)
    explanation_hi = models.TextField(blank=True)
    xp = models.PositiveSmallIntegerField(default=10)

    def __str__(self):
        return f"Q{self.pk}: {self.text_en[:50]}"


class AnswerOption(Localized):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="options")
    text_en = models.CharField(max_length=255)
    text_ta = models.CharField(max_length=255, blank=True)
    text_hi = models.CharField(max_length=255, blank=True)
    is_correct = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.text_en


class QuizAttempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="attempts")
    session_key = models.CharField(max_length=40, blank=True)
    level = models.ForeignKey(LearningLevel, on_delete=models.CASCADE, related_name="attempts")
    question_ids = models.JSONField(default=list)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    score = models.PositiveSmallIntegerField(default=0)
    total = models.PositiveSmallIntegerField(default=0)
    xp_earned = models.PositiveIntegerField(default=0)
    seconds_taken = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-started_at"]

    @property
    def accuracy(self):
        return round(100 * self.score / self.total) if self.total else 0


class AttemptAnswer(models.Model):
    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    option = models.ForeignKey(AnswerOption, null=True, blank=True, on_delete=models.SET_NULL)
    is_correct = models.BooleanField(default=False)
    xp_awarded = models.PositiveSmallIntegerField(default=0)

    class Meta:
        unique_together = [("attempt", "question")]  # one answer per question per attempt


class UserProgress(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="progress")
    level = models.ForeignKey(LearningLevel, on_delete=models.CASCADE, related_name="progress")
    best_accuracy = models.PositiveSmallIntegerField(default=0)
    best_score = models.PositiveSmallIntegerField(default=0)
    attempts = models.PositiveIntegerField(default=0)
    completed = models.BooleanField(default=False)

    class Meta:
        unique_together = [("user", "level")]


class Achievement(Localized):
    code = models.SlugField(unique=True)
    name_en = models.CharField(max_length=80)
    name_ta = models.CharField(max_length=80, blank=True)
    name_hi = models.CharField(max_length=80, blank=True)
    description_en = models.CharField(max_length=200)
    icon = models.CharField(max_length=8, default="🏅")

    def __str__(self):
        return self.name_en


class UserAchievement(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="achievements")
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE)
    earned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "achievement")]


class DailyChallenge(models.Model):
    date = models.DateField(unique=True)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    bonus_xp = models.PositiveSmallIntegerField(default=20)

    def __str__(self):
        return f"Daily {self.date}"


class DailyChallengeEntry(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    challenge = models.ForeignKey(DailyChallenge, on_delete=models.CASCADE)
    is_correct = models.BooleanField(default=False)

    class Meta:
        unique_together = [("user", "challenge")]  # one try per day


class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    language = models.ForeignKey(ProgrammingLanguage, on_delete=models.CASCADE)

    class Meta:
        unique_together = [("user", "language")]


class ContactMessage(models.Model):
    name = models.CharField(max_length=80)
    email = models.EmailField()
    subject = models.CharField(max_length=120)
    message = models.TextField(max_length=2000)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    handled = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} ({self.email})"
