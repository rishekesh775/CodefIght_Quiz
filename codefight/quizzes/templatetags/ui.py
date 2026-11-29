from django import template
from django.utils.html import format_html

from quizzes.i18n import ui_dict

register = template.Library()
_UI = ui_dict()


@register.simple_tag(takes_context=True)
def t(context, key):
    """Translatable UI string. JS swaps it live when the language changes."""
    lang = context.get("ui_lang", "en")
    entry = _UI.get(key) or {"en": key, "ta": key, "hi": key}
    return format_html('<span data-t="{}">{}</span>', key, entry.get(lang) or entry["en"])


@register.simple_tag(takes_context=True)
def tp(context, key):
    """Plain text for attributes such as placeholder (pair with data-tph)."""
    lang = context.get("ui_lang", "en")
    entry = _UI.get(key) or {"en": key}
    return entry.get(lang) or entry["en"]


@register.simple_tag(takes_context=True)
def tr(context, obj, field):
    """Database field in all 3 languages; English fallback when missing."""
    lang = context.get("ui_lang", "en")
    return format_html(
        '<span data-en="{}" data-ta="{}" data-hi="{}">{}</span>',
        obj.tr(field, "en"), obj.tr(field, "ta"), obj.tr(field, "hi"), obj.tr(field, lang),
    )


@register.simple_tag(takes_context=True)
def trtext(context, obj, field):
    return obj.tr(field, context.get("ui_lang", "en"))
