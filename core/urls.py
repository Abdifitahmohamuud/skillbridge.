"""URL routes for the SkillBridge core app."""

from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("skills/", views.skills_list, name="skills"),
    path("skills/add/", views.add_skill, name="add_skill"),
    path("skills/<slug:slug>/", views.skill_detail, name="skill_detail"),
    path("skills/<slug:slug>/edit/", views.edit_skill, name="edit_skill"),
    path("skills/<slug:slug>/delete/", views.delete_skill, name="delete_skill"),
    path("skills/<slug:slug>/book/", views.book_skill, name="book_skill"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/skills/", views.dashboard_skills, name="dashboard_skills"),
    path("dashboard/profile/", views.profile_view, name="profile"),
    path(
        "bookings/<int:pk>/<str:action>/",
        views.booking_action,
        name="booking_action",
    ),
]
