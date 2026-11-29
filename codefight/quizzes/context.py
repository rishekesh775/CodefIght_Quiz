from .i18n import ui_dict

_UI = ui_dict()
VALID_LANGS = ("en", "ta", "hi")


def current_lang(request):
    if getattr(request, "user", None) and request.user.is_authenticated:
        lang = request.user.profile.language
    else:
        lang = request.COOKIES.get("cf_lang", "en")
    return lang if lang in VALID_LANGS else "en"


def current_theme(request):
    if getattr(request, "user", None) and request.user.is_authenticated:
        return request.user.profile.theme
    theme = request.COOKIES.get("cf_theme", "dark")
    return theme if theme in ("dark", "light") else "dark"


def site(request):
    return {
        "ui_lang": current_lang(request),
        "ui_theme": current_theme(request),
        "ui_strings": _UI,
        "brand": "CODEFIGHT QUIZ",
    }
