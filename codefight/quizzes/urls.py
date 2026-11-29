from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("languages/", views.languages, name="languages"),
    path("languages/<slug:slug>/", views.language_detail, name="language_detail"),
    path("quiz/<slug:slug>/<int:number>/", views.quiz, name="quiz"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
    path("register/", views.register, name="register"),
    path("profile/", views.profile, name="profile"),
    path("api/quiz/start/", views.api_start, name="api_start"),
    path("api/quiz/answer/", views.api_answer, name="api_answer"),
    path("api/quiz/finish/", views.api_finish, name="api_finish"),
    path("api/lang/", views.api_lang, name="api_lang"),
    path("api/theme/", views.api_theme, name="api_theme"),
    path("api/intro/", views.api_intro, name="api_intro"),
    path("api/favorite/", views.api_favorite, name="api_favorite"),
    path("api/daily/", views.api_daily, name="api_daily"),
]
