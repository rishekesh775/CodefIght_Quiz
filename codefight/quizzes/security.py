from django.conf import settings
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.http import JsonResponse
from .forms import _


def client_ip(request):
    """Real client IP. X-Forwarded-For is trusted only when TRUST_PROXY=1 (behind your own proxy)."""
    if getattr(settings, "TRUST_PROXY", False):
        fwd = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def _keys(request, username):
    ip = client_ip(request)
    return f"login:ip:{ip}", f"login:user:{(username or '').lower()[:150]}"


class ThrottledLoginView(LoginView):
    """Login with brute-force protection: after N failures the IP+username is locked for a while."""

    def post(self, request, *args, **kwargs):
        username = request.POST.get("username", "")
        limit = settings.LOGIN_MAX_FAILURES
        k_ip, k_user = _keys(request, username)
        if cache.get(k_ip, 0) >= limit * 4 or cache.get(k_user, 0) >= limit:
            form = self.get_form()
            form.add_error(None, _("e_locked"))
            return self.render_to_response(self.get_context_data(form=form), status=429)
        return super().post(request, *args, **kwargs)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields["username"].label = _("f_username")
        form.fields["password"].label = _("f_password")
        return form

    def form_invalid(self, form):
        k_ip, k_user = _keys(self.request, self.request.POST.get("username", ""))
        for k in (k_ip, k_user):
            try:
                cache.add(k, 0, settings.LOGIN_LOCKOUT_SECONDS)
                cache.incr(k)
            except ValueError:
                cache.set(k, 1, settings.LOGIN_LOCKOUT_SECONDS)
        return super().form_invalid(form)

    def form_valid(self, form):
        cache.delete(_keys(self.request, form.get_user().get_username())[1])
        return super().form_valid(form)


def api_login_required(view):
    """JSON 401 for API calls instead of an HTML redirect."""
    from functools import wraps

    @wraps(view)
    def wrapper(request, *a, **kw):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "login_required"}, status=401)
        return view(request, *a, **kw)
    return wrapper


def protect_admin_login(site):
    """Apply the same brute-force lockout to /admin/login/."""
    from django.http import HttpResponse
    original = site.login

    def login(request, extra_context=None):
        if request.method != "POST":
            return original(request, extra_context)
        username = request.POST.get("username", "")
        k_ip, k_user = _keys(request, "admin:" + username)
        if cache.get(k_ip, 0) >= settings.LOGIN_MAX_FAILURES * 4 or cache.get(k_user, 0) >= settings.LOGIN_MAX_FAILURES:
            return HttpResponse("Too many failed attempts. Please wait 15 minutes.", status=429, content_type="text/plain")
        response = original(request, extra_context)
        if response.status_code == 302:
            cache.delete(k_user)
        else:
            for k in (k_ip, k_user):
                try:
                    cache.add(k, 0, settings.LOGIN_LOCKOUT_SECONDS)
                    cache.incr(k)
                except ValueError:
                    cache.set(k, 1, settings.LOGIN_LOCKOUT_SECONDS)
        return response
    site.login = login
