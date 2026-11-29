from django import forms
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import translation
from django.utils.functional import lazy

from .i18n import UI


def _ui(key):
    idx = {"en": 0, "ta": 1, "hi": 2}.get(translation.get_language() or "en", 0)
    return UI[key][idx] or UI[key][0]


_ = lazy(_ui, str)   # _("key") -> text in the visitor's interface language

from .models import ContactMessage, UserProfile

RESERVED_USERNAMES = {"admin", "administrator", "root", "support", "staff", "moderator", "codefight",
                      "system", "owner", "help", "info", "contact", "official"}


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text=_("h_email"), label=_("f_email"))

    class Meta:
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, label, hint in (("username", "f_username", "h_username"), ("password1", "f_password", "h_password"),
                                  ("password2", "f_password2", "h_password2")):
            self.fields[name].label = _(label)
            self.fields[name].help_text = _(hint)

    def clean_username(self):
        username = super().clean_username()
        if not username:          # Django already reported a duplicate
            return username
        if len(username) > 30:
            raise forms.ValidationError(_("e_username_len"))
        if username.lower() in RESERVED_USERNAMES:
            raise forms.ValidationError(_("e_reserved"))
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(_("e_email_taken"))
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ("avatar", "language", "theme", "skip_intro")

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if avatar and hasattr(avatar, "size") and avatar.size > settings.AVATAR_MAX_BYTES:
            raise forms.ValidationError(_("e_img_big"))
        if avatar and hasattr(avatar, "image"):
            w, h = avatar.image.size
            if w > 4000 or h > 4000:
                raise forms.ValidationError(_("e_img_px"))
        return avatar


class ContactForm(forms.ModelForm):
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}))  # honeypot

    class Meta:
        model = ContactMessage
        fields = ("name", "email", "subject", "message")

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("Spam detected.")
        return ""

    def clean_message(self):
        msg = self.cleaned_data["message"].strip()
        if len(msg) < 10:
            raise forms.ValidationError(_("e_msg_short"))
        return msg
