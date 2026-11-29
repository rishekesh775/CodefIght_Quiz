from django.core.management.base import BaseCommand

from quizzes.i18n import stage_names
from quizzes.bank import build_all
from quizzes.bank.loader import load_bank
from quizzes.importer import import_questions
from quizzes.models import Achievement, LearningLevel, ProgrammingLanguage
from quizzes.seed_data import SAMPLE_QUESTIONS

import json

PATHS = [
    # slug, name, theme, color, (en, ta, hi) description
    ("python", "Python", "python", "#3b82f6", ("Readable, powerful and the best first language.", "படிக்க எளிதான, சக்திவாய்ந்த, முதல் மொழியாகச் சிறந்தது.", "पढ़ने में आसान, शक्तिशाली और पहली भाषा के लिए सर्वश्रेष्ठ।")),
    ("c", "C", "c", "#22c55e", ("The foundation of modern systems programming.", "நவீன சிஸ்டம் நிரலாக்கத்தின் அடித்தளம்.", "आधुनिक सिस्टम प्रोग्रामिंग की नींव।")),
    ("cpp", "C++", "cpp", "#8b5cf6", ("Speed and object-oriented design together.", "வேகமும் பொருள்நோக்கு வடிவமைப்பும் ஒன்றாக.", "गति और ऑब्जेक्ट-ओरिएंटेड डिज़ाइन एक साथ।")),
    ("java", "Java", "java", "#fb923c", ("Write once, run anywhere on the JVM.", "ஒருமுறை எழுதுங்கள், JVM-இல் எங்கும் இயக்குங்கள்.", "एक बार लिखें, JVM पर कहीं भी चलाएँ।")),
    ("javascript", "JavaScript", "javascript", "#facc15", ("The language of every web browser.", "ஒவ்வொரு இணைய உலாவியின் மொழி.", "हर वेब ब्राउज़र की भाषा।")),
    ("html-css", "HTML and CSS", "web", "#e879f9", ("Build and style real web pages.", "உண்மையான இணையப் பக்கங்களை உருவாக்கி அழகுபடுத்துங்கள்.", "असली वेब पेज बनाएँ और सजाएँ।")),
    ("sql", "SQL", "sql", "#22d3ee", ("Ask databases the right questions.", "தரவுத்தளங்களிடம் சரியான கேள்விகளைக் கேளுங்கள்.", "डेटाबेस से सही सवाल पूछना सीखें।")),
    ("dsa", "Data Structures and Algorithms", "dsa", "#f472b6", ("Think in trees, graphs and clean algorithms.", "மரங்கள், வரைபடங்கள், தூய படிமுறைகளில் சிந்தியுங்கள்.", "ट्री, ग्राफ़ और साफ़ एल्गोरिदम में सोचें।")),
    ("django", "Django and Python Full Stack", "django", "#10b981", ("From browser request to database and back.", "உலாவி கோரிக்கையிலிருந்து தரவுத்தளம் வரை, மீண்டும் உலாவிக்கு.", "ब्राउज़र रिक्वेस्ट से डेटाबेस तक और वापस।")),
    ("react", "React and Web Development", "react", "#38bdf8", ("Compose interfaces from reusable components.", "மீண்டும் பயன்படுத்தக்கூடிய கூறுகளால் இடைமுகங்களை அமையுங்கள்.", "दोबारा इस्तेमाल होने वाले कॉम्पोनेंट से इंटरफ़ेस बनाएँ।")),
]

ACHIEVEMENTS = [
    ("first-quiz", "🎯", ("First Quiz Completed", "முதல் வினாடி வினா முடிந்தது", "पहला क्विज़ पूरा"), "Finish any quiz."),
    ("perfect-score", "💯", ("Perfect Score", "முழு மதிப்பெண்", "पूरे अंक"), "Answer every question in a quiz correctly."),
    ("levels-10", "🔟", ("10 Levels Completed", "10 நிலைகள் முடிந்தன", "10 लेवल पूरे"), "Complete 10 levels."),
    ("levels-50", "🚀", ("50 Levels Completed", "50 நிலைகள் முடிந்தன", "50 लेवल पूरे"), "Complete 50 levels."),
    ("coding-champion", "🏆", ("Coding Champion", "கோடிங் சாம்பியன்", "कोडिंग चैंपियन"), "Reach 1,500 XP."),
    ("streak-7", "🔥", ("Seven-Day Learning Streak", "ஏழு நாள் கற்றல் தொடர்", "सात दिन की लर्निंग स्ट्रीक"), "Learn on 7 days in a row."),
]


def difficulty_for(n):
    return "easy" if n <= 30 else "medium" if n <= 70 else "hard"


class Command(BaseCommand):
    help = "Create the 10 learning paths, 100 levels each, achievements and the question bank."

    def handle(self, *args, **opts):
        for order, (slug, name, theme, color, desc) in enumerate(PATHS):
            lang, _ = ProgrammingLanguage.objects.update_or_create(slug=slug, defaults={
                "name": name, "theme": theme, "color": color, "order": order,
                "description_en": desc[0], "description_ta": desc[1], "description_hi": desc[2]})
            stages = stage_names(slug)
            for n in range(1, 101):
                en, ta, hi = stages[(n - 1) // 10]
                LearningLevel.objects.update_or_create(language=lang, number=n, defaults={
                    "title_en": f"{en} ({n})", "title_ta": f"{ta} ({n})" if ta else "",
                    "title_hi": f"{hi} ({n})" if hi else "", "difficulty": difficulty_for(n)})
        for code, icon, names, desc in ACHIEVEMENTS:
            Achievement.objects.update_or_create(code=code, defaults={
                "icon": icon, "name_en": names[0], "name_ta": names[1], "name_hi": names[2], "description_en": desc})
        from quizzes.models import Question
        if not Question.objects.exists():
            created, errors = import_questions(json.dumps(SAMPLE_QUESTIONS), "json")
            self.stdout.write(f"Sample questions created: {created}")
            for e in errors:
                self.stderr.write(e)
        if Question.objects.count() < 100:
            made = load_bank(build_all())
            self.stdout.write(f"Generated question bank loaded: {made} questions")
        else:
            self.stdout.write("Question bank already loaded; skipped.")
        self.stdout.write(self.style.SUCCESS("Seeded 10 paths x 100 levels, achievements and questions."))
