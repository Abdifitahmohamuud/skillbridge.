"""Automated tests for SkillBridge (run against PostgreSQL).

Coverage
--------
* Models, relationships and database constraints
* Registration, login (username or email), logout and safe redirects
* Skill browsing, search, filters, sorting, pagination and AJAX partials
* Skill CRUD with ownership checks and server-side validation
* Booking requests, duplicate protection and status transitions
* Dashboards, profile editing, admin screens and custom error pages
"""

from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import BookingForm, ProfileForm, RegisterForm, SkillForm
from .models import Booking, Category, Skill, User

User = get_user_model()

PASSWORD = "BridgePass2026!"

# Fast hasher for tests only — production keeps Django's default PBKDF2 hasher.
FAST_HASHER = override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)


def make_user(
    username,
    *,
    email=None,
    password=PASSWORD,
    role=User.Role.BOTH,
    first_name="Test",
    last_name="Member",
    **extra,
):
    return User.objects.create_user(
        username=username,
        email=email or f"{username}@example.com",
        password=password,
        first_name=first_name,
        last_name=last_name,
        role=role,
        **extra,
    )


def make_booking(
    *,
    skill,
    learner,
    status=Booking.Status.PENDING,
    days=7,
    hour=18,
    message="I want to learn this step by step with some practice.",
):
    today = timezone.localdate()
    return Booking.objects.create(
        skill=skill,
        learner=learner,
        teacher=skill.teacher,
        preferred_date=today + timedelta(days=days),
        preferred_time=time(hour, 30),
        message=message,
        status=status,
    )


@FAST_HASHER
class ModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.arts = Category.objects.create(
            name="Creative Arts", description="Make things with your hands.", icon="🎨", tone="coral"
        )
        cls.maya = make_user(
            "maya", first_name="Maya", last_name="Chen", role=User.Role.TEACHER, location="Nairobi"
        )
        cls.amina = make_user(
            "amina", first_name="Amina", last_name="Okafor", role=User.Role.LEARNER
        )
        cls.tunde = make_user("tunde", first_name="Tunde", last_name="Balogun")
        cls.skill = Skill.objects.create(
            teacher=cls.maya,
            category=cls.arts,
            title="Beginner watercolor postcards",
            description="Paint three postcards with simple washes and a few easy brush tricks.",
            mode=Skill.Mode.ONLINE,
            availability="Weekend mornings",
            duration_minutes=90,
        )

    # ---- User -----------------------------------------------------------
    def test_user_display_helpers(self):
        self.assertEqual(self.maya.display_name, "Maya Chen")
        self.assertEqual(self.maya.initials, "MC")
        self.assertEqual(self.maya.skills_shared_count, 1)
        self.assertIn(
            self.maya.avatar_tone, ("cobalt", "lime", "lilac", "coral", "sky", "sun")
        )
        self.assertEqual(str(self.maya), "maya")

    def test_display_name_and_initials_fall_back_gracefully(self):
        nameless = make_user("solo", first_name="", last_name="", email="solo@example.com")
        self.assertEqual(nameless.display_name, "solo")
        self.assertEqual(nameless.initials, "SO")

        self.amina.first_name = ""
        self.amina.last_name = ""
        self.assertEqual(self.amina.display_name, "amina")
        self.amina.first_name = "Amina"
        self.assertEqual(self.amina.initials, "AM")

    def test_skills_shared_count_only_counts_published_skills(self):
        Skill.objects.create(
            teacher=self.maya,
            category=self.arts,
            title="Paused pottery workshop",
            description="A paused class that should not count towards shared skills.",
            mode=Skill.Mode.ONLINE,
            availability="Weekends",
            duration_minutes=60,
            is_active=False,
        )
        self.assertEqual(self.maya.skills_shared_count, 1)

    def test_email_is_unique(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                make_user("clone", email="maya@example.com")

    # ---- Category & Skill ----------------------------------------------
    def test_category_slug_is_generated_and_kept_unique(self):
        self.assertEqual(self.arts.slug, "creative-arts")
        other = Category.objects.create(name="Creative Arts!", icon="🎨")
        self.assertEqual(other.slug, "creative-arts-2")
        self.assertEqual(str(other), "Creative Arts!")

    def test_skill_slug_and_duration_label(self):
        self.assertEqual(self.skill.slug, "beginner-watercolor-postcards")
        self.assertEqual(self.skill.duration_label, "1h 30m")
        self.assertEqual(
            Skill.objects.create(
                teacher=self.tunde,
                category=self.arts,
                title="Beginner watercolor postcards",
                description="A second class with the same title from a different teacher.",
                mode=Skill.Mode.ONLINE,
                availability="Evenings",
                duration_minutes=60,
            ).slug,
            "beginner-watercolor-postcards-2",
        )
        self.assertEqual(Skill(duration_minutes=60).duration_label, "1 hour")
        self.assertEqual(Skill(duration_minutes=120).duration_label, "2 hours")
        self.assertEqual(Skill(duration_minutes=45).duration_label, "45 min")
        self.assertEqual(str(self.skill), "Beginner watercolor postcards")
        self.assertEqual(self.skill.get_absolute_url(), "/skills/beginner-watercolor-postcards/")

    def test_duplicate_title_for_same_teacher_is_rejected_by_database(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Skill.objects.create(
                    teacher=self.maya,
                    category=self.arts,
                    title="Beginner watercolor postcards",
                    description="A duplicate title that the database must reject outright.",
                    mode=Skill.Mode.ONLINE,
                    availability="Evenings",
                    duration_minutes=60,
                )

    def test_in_person_and_hybrid_skills_need_a_location(self):
        for mode in (Skill.Mode.IN_PERSON, Skill.Mode.HYBRID):
            skill = Skill(
                teacher=self.maya,
                category=self.arts,
                title=f"A class in {mode} mode",
                description="A sufficiently long description for validation purposes.",
                mode=mode,
                availability="Weekends",
                duration_minutes=60,
                location="   ",
            )
            with self.assertRaises(ValidationError) as ctx:
                skill.full_clean()
            self.assertIn("location", ctx.exception.message_dict)

        online = Skill(
            teacher=self.maya,
            category=self.arts,
            title="An online-only class",
            description="A sufficiently long description for validation purposes.",
            mode=Skill.Mode.ONLINE,
            availability="Weekends",
            duration_minutes=60,
        )
        online.full_clean()  # does not raise
        self.assertFalse(online.needs_location)

    def test_skill_field_validation(self):
        skill = Skill(
            teacher=self.maya,
            category=self.arts,
            title="abc",
            description="too short",
            mode=Skill.Mode.ONLINE,
            availability="Weekends",
            duration_minutes=5,
        )
        with self.assertRaises(ValidationError) as ctx:
            skill.full_clean()
        errors = ctx.exception.message_dict
        self.assertIn("title", errors)
        self.assertIn("description", errors)
        self.assertIn("duration_minutes", errors)

    def test_category_with_skills_cannot_be_deleted(self):
        with self.assertRaises(ProtectedError):
            self.arts.delete()

    def test_deleting_teacher_cascades_skills(self):
        teacher = make_user("temp_teacher", email="temp@example.com")
        Skill.objects.create(
            teacher=teacher,
            category=self.arts,
            title="Temporary class for cascade test",
            description="A valid description that is long enough for the model validator.",
            mode=Skill.Mode.ONLINE,
            availability="Weekends",
            duration_minutes=60,
        )
        teacher.delete()
        self.assertFalse(Skill.objects.filter(title="Temporary class for cascade test").exists())

    # ---- Booking --------------------------------------------------------
    def test_booking_fills_teacher_and_saves(self):
        booking = Booking(
            skill=self.skill,
            learner=self.amina,
            preferred_date=timezone.localdate() + timedelta(days=3),
            preferred_time=time(19, 0),
            message="I have never painted before and want the basics.",
        )
        self.assertIsNone(booking.teacher_id)
        booking.full_clean()
        self.assertEqual(booking.teacher_id, self.maya.id)
        booking.save()
        self.assertEqual(booking.status, Booking.Status.PENDING)
        self.assertTrue(booking.is_open)
        self.assertFalse(booking.is_upcoming)  # only accepted requests count as upcoming
        self.assertEqual(str(booking), "amina → Beginner watercolor postcards (Pending)")
        self.assertIn(booking, self.amina.bookings_made.all())
        self.assertIn(booking, self.maya.bookings_received.all())
        self.assertIn(booking, self.skill.bookings.all())

        booking.status = Booking.Status.ACCEPTED
        booking.save(update_fields=["status"])
        self.assertTrue(booking.is_upcoming)

    def test_booking_rejects_past_and_far_future_dates(self):
        today = timezone.localdate()
        base = dict(
            skill=self.skill,
            learner=self.amina,
            preferred_time=time(19, 0),
            message="I have never painted before and want the basics.",
        )
        past = Booking(**base, preferred_date=today - timedelta(days=1))
        with self.assertRaises(ValidationError) as ctx:
            past.full_clean()
        self.assertIn("preferred_date", ctx.exception.message_dict)

        far = Booking(**base, preferred_date=today + timedelta(days=181))
        with self.assertRaises(ValidationError) as ctx:
            far.full_clean()
        self.assertIn("preferred_date", ctx.exception.message_dict)

        today_booking = Booking(**base, preferred_date=today)
        today_booking.full_clean()  # today is allowed

    def test_booking_rejects_own_skill_and_inactive_skill(self):
        own = Booking(
            skill=self.skill,
            learner=self.maya,
            preferred_date=timezone.localdate() + timedelta(days=2),
            preferred_time=time(19, 0),
            message="Requesting my own class should never be allowed.",
        )
        with self.assertRaises(ValidationError) as ctx:
            own.full_clean()
        self.assertIn("cannot request a lesson for your own skill", str(ctx.exception))

        paused = Skill.objects.create(
            teacher=self.maya,
            category=self.arts,
            title="Paused photography walk",
            description="A paused skill that should reject new booking requests.",
            mode=Skill.Mode.ONLINE,
            availability="Weekends",
            duration_minutes=60,
            is_active=False,
        )
        booking = Booking(
            skill=paused,
            learner=self.amina,
            preferred_date=timezone.localdate() + timedelta(days=2),
            preferred_time=time(19, 0),
            message="Trying to book a paused skill should not be allowed.",
        )
        with self.assertRaises(ValidationError) as ctx:
            booking.full_clean()
        self.assertIn("no longer accepting requests", str(ctx.exception))

    def test_booking_rejects_short_message(self):
        booking = Booking(
            skill=self.skill,
            learner=self.amina,
            preferred_date=timezone.localdate() + timedelta(days=2),
            preferred_time=time(19, 0),
            message="too short",
        )
        with self.assertRaises(ValidationError) as ctx:
            booking.full_clean()
        self.assertIn("message", ctx.exception.message_dict)

    def test_duplicate_open_booking_is_rejected_by_validation_and_database(self):
        first = make_booking(skill=self.skill, learner=self.amina)
        second = Booking(
            skill=self.skill,
            learner=self.amina,
            preferred_date=timezone.localdate() + timedelta(days=10),
            preferred_time=time(10, 0),
            message="A second request while the first one is still open.",
        )
        with self.assertRaises(ValidationError) as ctx:
            second.full_clean()
        self.assertIn("already have an open request", str(ctx.exception))

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Booking.objects.create(
                    skill=self.skill,
                    learner=self.amina,
                    teacher=self.maya,
                    preferred_date=timezone.localdate() + timedelta(days=10),
                    preferred_time=time(10, 0),
                    message="Bypassing clean() must still hit the partial unique constraint.",
                )

        # Once the first request is closed, a new one is allowed.
        first.status = Booking.Status.CANCELLED
        first.save(update_fields=["status"])
        second.full_clean()
        second.save()
        self.assertEqual(Booking.objects.filter(skill=self.skill, learner=self.amina).count(), 2)

    def test_accepted_booking_also_blocks_a_second_open_request(self):
        first = make_booking(skill=self.skill, learner=self.amina, status=Booking.Status.ACCEPTED)
        second = Booking(
            skill=self.skill,
            learner=self.amina,
            preferred_date=timezone.localdate() + timedelta(days=10),
            preferred_time=time(10, 0),
            message="An accepted request is still open, so this should fail.",
        )
        with self.assertRaises(ValidationError):
            second.full_clean()
        first.status = Booking.Status.COMPLETED
        first.save(update_fields=["status"])
        second.full_clean()  # completed requests no longer block

    def test_deleting_learner_cascades_bookings(self):
        make_booking(skill=self.skill, learner=self.amina)
        self.amina.delete()
        self.assertEqual(Booking.objects.count(), 0)


@FAST_HASHER
class AuthTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.amina = make_user(
            "amina", email="amina@example.com", first_name="Amina", last_name="Okafor"
        )
        cls.brian = make_user(
            "brian", email="brian@example.com", first_name="Brian", last_name="Otieno"
        )

    def register_payload(self, **overrides):
        data = {
            "first_name": "Grace",
            "last_name": "Wanjiku",
            "username": "grace",
            "email": "Grace@Example.com",
            "role": "learner",
            "password1": "Watercolour-Bridge-2026",
            "password2": "Watercolour-Bridge-2026",
            "terms": "on",
        }
        data.update(overrides)
        return data

    def test_register_page_loads(self):
        response = self.client.get(reverse("register"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/register.html")
        self.assertContains(response, "Create your account")

    def test_register_creates_account_logs_in_and_redirects(self):
        response = self.client.post(reverse("register"), self.register_payload(), follow=True)
        self.assertRedirects(response, reverse("dashboard"))
        user = User.objects.get(username="grace")
        self.assertEqual(user.email, "grace@example.com")
        self.assertEqual(user.first_name, "Grace")
        self.assertEqual(user.role, User.Role.LEARNER)
        self.assertTrue(user.check_password("Watercolour-Bridge-2026"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertContains(response, "Welcome to SkillBridge, Grace")
        self.assertContains(response, "Welcome back, Grace")

    def test_register_rejects_duplicate_email_case_insensitively(self):
        response = self.client.post(
            reverse("register"), self.register_payload(email="AMINA@example.com")
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["form"].errors)
        self.assertContains(response, "An account with this email already exists")
        self.assertFalse(User.objects.filter(username="grace").exists())

    def test_register_rejects_taken_username_and_mismatched_passwords(self):
        response = self.client.post(
            reverse("register"),
            self.register_payload(
                username="amina",
                email="new@example.com",
                password2="Different-Password-2026",
            ),
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("username", form.errors)
        self.assertIn("password2", form.errors)

    def test_register_rejects_weak_password_and_missing_terms(self):
        response = self.client.post(
            reverse("register"),
            self.register_payload(
                email="weak@example.com", username="weakling", password1="12345678", password2="12345678", terms=""
            ),
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("password2", form.errors)
        self.assertIn("terms", form.errors)

    def test_register_requires_names_and_valid_email(self):
        response = self.client.post(
            reverse("register"),
            self.register_payload(
                first_name="A", last_name="", email="not-an-email", username="shorty"
            ),
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        for field in ("first_name", "last_name", "email"):
            self.assertIn(field, form.errors)

    def test_register_honours_only_safe_next_redirects(self):
        response = self.client.post(
            reverse("register") + "?next=/skills/add/", self.register_payload()
        )
        self.assertRedirects(response, "/skills/add/")
        self.client.logout()

        response = self.client.post(
            reverse("register") + "?next=https://evil.example/phish",
            self.register_payload(username="grace2", email="grace2@example.com"),
        )
        self.assertRedirects(response, reverse("dashboard"))

    def test_authenticated_users_are_sent_to_dashboard(self):
        self.client.force_login(self.amina)
        self.assertRedirects(self.client.get(reverse("register")), reverse("dashboard"))
        self.assertRedirects(self.client.get(reverse("login")), reverse("dashboard"))

    def test_login_with_username(self):
        response = self.client.post(
            reverse("login"),
            {"username": "amina", "password": PASSWORD},
            follow=True,
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.amina.pk)
        self.assertContains(response, "Welcome back, Amina")

    def test_login_with_email_is_case_insensitive(self):
        response = self.client.post(
            reverse("login"),
            {"username": "AMINA@example.com", "password": PASSWORD},
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.amina.pk)

    def test_login_rejects_wrong_password(self):
        response = self.client.post(
            reverse("login"), {"username": "amina", "password": "not-the-password"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("__all__", response.context["form"].errors)
        self.assertContains(response, "do not match")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_redirects_to_next(self):
        response = self.client.post(
            reverse("login") + "?next=" + reverse("add_skill"),
            {"username": "amina", "password": PASSWORD},
        )
        self.assertRedirects(response, reverse("add_skill"))

    def test_login_ignores_external_next(self):
        response = self.client.post(
            reverse("login") + "?next=https://evil.example/",
            {"username": "amina", "password": PASSWORD},
        )
        self.assertRedirects(response, reverse("dashboard"))

    def test_login_required_pages_redirect_to_login(self):
        for url in (
            reverse("dashboard"),
            reverse("dashboard_skills"),
            reverse("add_skill"),
            reverse("profile"),
            reverse("book_skill", kwargs={"slug": "anything"}),
        ):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertTrue(response["Location"].startswith(reverse("login")), url)

    def test_logout_requires_post_and_signs_user_out(self):
        self.client.force_login(self.amina)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)

        response = self.client.post(reverse("logout"), follow=True)
        self.assertRedirects(response, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(response, "You are signed out")

    def test_register_form_validation_rules(self):
        data = self.register_payload(password1="short", password2="short", email="bad")
        data["terms"] = ""  # unchecked checkbox
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)
        self.assertIn("password2", form.errors)
        self.assertIn("terms", form.errors)


@FAST_HASHER
class SkillBrowseTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.arts = Category.objects.create(name="Creative Arts", icon="🎨", tone="coral")
        cls.tech = Category.objects.create(name="Technology & Code", icon="💻", tone="cobalt")
        cls.maya = make_user("maya", first_name="Maya", last_name="Chen", role=User.Role.TEACHER)
        cls.tunde = make_user("tunde", first_name="Tunde", last_name="Balogun", role=User.Role.TEACHER)
        cls.amina = make_user("amina", first_name="Amina", last_name="Okafor", role=User.Role.LEARNER)
        cls.staff = make_user("admin", email="admin@example.com", is_staff=True)
        cls.gone = make_user("gone", email="gone@example.com", is_active=False)

        cls.watercolor = Skill.objects.create(
            teacher=cls.maya,
            category=cls.arts,
            title="Beginner watercolor postcards",
            description="A practical hands-on session with a clear plan you can keep using.",
            mode=Skill.Mode.IN_PERSON,
            location="Westlands library",
            availability="Weekend mornings",
            duration_minutes=90,
        )
        cls.python = Skill.objects.create(
            teacher=cls.tunde,
            category=cls.tech,
            title="Your first Python automation",
            description="A practical hands-on session with a clear plan you can keep using.",
            mode=Skill.Mode.ONLINE,
            availability="Weekday evenings",
            duration_minutes=60,
        )
        cls.extras = []
        for i in range(1, 10):
            mode = Skill.Mode.ONLINE
            location = ""
            if i == 4:
                mode, location = Skill.Mode.IN_PERSON, "Nairobi CBD"
            elif i == 7:
                mode, location = Skill.Mode.HYBRID, "Nairobi CBD"
            cls.extras.append(
                Skill.objects.create(
                    teacher=cls.maya if i % 2 else cls.tunde,
                    category=cls.arts if i % 3 == 0 else cls.tech,
                    title=f"Extra skill number {i}",
                    description="A practical hands-on session with a clear plan you can keep using.",
                    level=Skill.Level.INTERMEDIATE if i % 3 == 0 else Skill.Level.BEGINNER,
                    mode=mode,
                    location=location,
                    availability="Weekday evenings",
                    duration_minutes=30 + i,
                )
            )

        cls.paused = Skill.objects.create(
            teacher=cls.maya,
            category=cls.arts,
            title="Paused pottery workshop",
            description="This paused class must never appear on the public board at all.",
            mode=Skill.Mode.ONLINE,
            availability="Weekends",
            duration_minutes=75,
            is_active=False,
        )
        cls.hidden = Skill.objects.create(
            teacher=cls.gone,
            category=cls.tech,
            title="Hidden skill from a former member",
            description="Skills from deactivated members are hidden from the public board.",
            mode=Skill.Mode.ONLINE,
            availability="Weekends",
            duration_minutes=50,
        )

    # ---- Public pages ---------------------------------------------------
    def test_home_page_uses_live_database_stats(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/home.html")
        stats = response.context["stats"]
        self.assertEqual(stats["skills"], 11)  # excludes paused and inactive teacher
        self.assertEqual(stats["teachers"], 2)
        self.assertEqual(stats["members"], 4)  # excludes the inactive member
        self.assertEqual(stats["completed"], 0)
        self.assertEqual(len(response.context["featured_skills"]), 6)
        counts = {c.slug: c.public_skill_count for c in response.context["categories"]}
        self.assertEqual(counts, {"creative-arts": 4, "technology-code": 7})

    def test_about_page_uses_live_database_stats(self):
        response = self.client.get(reverse("about"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/about.html")
        self.assertEqual(response.context["stats"]["skills"], 11)
        self.assertEqual(response.context["stats"]["categories"], 2)
        self.assertEqual(response.context["stats"]["members"], 4)

    def test_skills_board_lists_only_public_skills_with_pagination(self):
        response = self.client.get(reverse("skills"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/skills_list.html")
        self.assertEqual(response.context["total_count"], 11)
        self.assertEqual(response.context["board_total"], 11)
        self.assertEqual(len(response.context["skills"]), 9)
        self.assertEqual(response.context["page_obj"].number, 1)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 2)
        self.assertNotContains(response, "Paused pottery workshop")
        self.assertNotContains(response, "Hidden skill from a former member")

        page_two = self.client.get(reverse("skills"), {"page": 2})
        self.assertEqual(len(page_two.context["skills"]), 2)
        self.assertEqual(page_two.context["page_obj"].number, 2)

        out_of_range = self.client.get(reverse("skills"), {"page": 99})
        self.assertEqual(out_of_range.context["page_obj"].number, 2)

    def test_search_matches_title_teacher_and_category(self):
        by_title = self.client.get(reverse("skills"), {"q": "PYTHON"})
        self.assertEqual(by_title.context["total_count"], 1)
        self.assertEqual(by_title.context["q"], "PYTHON")

        by_teacher = self.client.get(reverse("skills"), {"q": "Maya"})
        self.assertEqual(by_teacher.context["total_count"], 6)

        by_category = self.client.get(reverse("skills"), {"q": "Technology"})
        self.assertEqual(by_category.context["total_count"], 7)

    def test_search_with_no_matches_shows_empty_state(self):
        response = self.client.get(reverse("skills"), {"q": "underwater basket weaving"})
        self.assertEqual(response.context["total_count"], 0)
        self.assertContains(response, "No skills match yet")
        self.assertTrue(response.context["has_filters"])

    def test_category_filter(self):
        response = self.client.get(reverse("skills"), {"category": "creative-arts"})
        self.assertEqual(response.context["total_count"], 4)
        self.assertEqual(response.context["active_category"], self.arts)
        self.assertTrue(response.context["has_filters"])
        self.assertEqual(
            {s.category_id for s in response.context["skills"]}, {self.arts.id}
        )

    def test_unknown_category_is_ignored(self):
        response = self.client.get(reverse("skills"), {"category": "does-not-exist"})
        self.assertEqual(response.context["total_count"], 11)
        self.assertEqual(response.context["selected_category"], "")
        self.assertIsNone(response.context["active_category"])

    def test_level_and_mode_filters(self):
        level = self.client.get(reverse("skills"), {"level": "intermediate"})
        self.assertEqual(level.context["total_count"], 3)
        self.assertEqual(
            {s.level for s in level.context["skills"]}, {Skill.Level.INTERMEDIATE}
        )

        in_person = self.client.get(reverse("skills"), {"mode": "in_person"})
        self.assertEqual(in_person.context["total_count"], 2)
        self.assertEqual({s.mode for s in in_person.context["skills"]}, {Skill.Mode.IN_PERSON})

        hybrid = self.client.get(reverse("skills"), {"mode": "hybrid"})
        self.assertEqual(hybrid.context["total_count"], 1)

    def test_invalid_level_and_mode_are_ignored(self):
        response = self.client.get(reverse("skills"), {"level": "guru", "mode": "telepathy"})
        self.assertEqual(response.context["total_count"], 11)
        self.assertEqual(response.context["selected_level"], "")
        self.assertEqual(response.context["selected_mode"], "")

    def test_combined_filters(self):
        response = self.client.get(
            reverse("skills"),
            {"q": "Extra", "category": "creative-arts", "level": "intermediate", "mode": "online"},
        )
        # Creative Arts extras are 3, 6 and 9; all are intermediate and online.
        self.assertEqual(response.context["total_count"], 3)
        self.assertEqual(
            {s.title for s in response.context["skills"]},
            {"Extra skill number 3", "Extra skill number 6", "Extra skill number 9"},
        )
        self.assertTrue(response.context["has_filters"])

        narrower = self.client.get(
            reverse("skills"),
            {"q": "Extra", "category": "creative-arts", "level": "intermediate", "mode": "hybrid"},
        )
        self.assertEqual(narrower.context["total_count"], 0)

    def test_sorting_options(self):
        title = self.client.get(reverse("skills"), {"sort": "title"})
        self.assertEqual(title.context["skills"][0].title, "Beginner watercolor postcards")

        longest = self.client.get(reverse("skills"), {"sort": "longest"})
        self.assertEqual(longest.context["skills"][0].title, "Beginner watercolor postcards")

        shortest = self.client.get(reverse("skills"), {"sort": "shortest"})
        self.assertEqual(shortest.context["skills"][0].title, "Extra skill number 1")

        newest = self.client.get(reverse("skills"), {"sort": "newest"})
        self.assertEqual(len(newest.context["skills"]), 9)

        invalid = self.client.get(reverse("skills"), {"sort": "random"})
        self.assertEqual(invalid.context["sort"], "newest")

    def test_ajax_request_returns_only_the_results_partial(self):
        response = self.client.get(
            reverse("skills"),
            {"q": "python"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "partials/skill_grid.html")
        self.assertTemplateNotUsed(response, "core/skills_list.html")
        self.assertTemplateNotUsed(response, "base.html")
        self.assertNotContains(response, "<!DOCTYPE html>")
        self.assertContains(response, 'id="skills-results"')
        self.assertContains(response, "1</strong> skill found")
        self.assertContains(response, "Your first Python automation")
        self.assertNotContains(response, "Extra skill number 1")

    def test_ajax_pagination_keeps_filters_in_links(self):
        response = self.client.get(
            reverse("skills"),
            {"category": "creative-arts"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.context["total_count"], 4)
        self.assertContains(response, "4</strong> skills found")

    # ---- Detail page ----------------------------------------------------
    def test_skill_detail_shows_related_skills_from_same_category(self):
        response = self.client.get(self.watercolor.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/skill_detail.html")
        self.assertEqual(response.context["skill"], self.watercolor)
        self.assertFalse(response.context["is_owner"])
        self.assertFalse(response.context["has_open_booking"])
        related = response.context["related_skills"]
        self.assertEqual(len(related), 3)
        self.assertNotIn(self.watercolor, related)
        self.assertEqual({s.category_id for s in related}, {self.arts.id})
        self.assertNotIn(self.paused, related)
        self.assertEqual(response.context["teacher_stats"]["active_skills"], 6)
        self.assertContains(response, "Maya Chen")

    def test_paused_skill_is_hidden_from_public_and_other_members(self):
        url = self.paused.get_absolute_url()
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.amina)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.maya)  # owner
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.staff)  # staff
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_missing_skill_returns_custom_404(self):
        response = self.client.get(reverse("skill_detail", kwargs={"slug": "nope"}))
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")


@FAST_HASHER
class SkillCrudTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.arts = Category.objects.create(name="Creative Arts", icon="🎨", tone="coral")
        cls.tech = Category.objects.create(name="Technology & Code", icon="💻", tone="cobalt")
        cls.maya = make_user("maya", first_name="Maya", last_name="Chen", role=User.Role.TEACHER)
        cls.tunde = make_user("tunde", first_name="Tunde", last_name="Balogun", role=User.Role.TEACHER)
        cls.amina = make_user("amina", first_name="Amina", last_name="Okafor", role=User.Role.LEARNER)
        cls.watercolor = Skill.objects.create(
            teacher=cls.maya,
            category=cls.arts,
            title="Beginner watercolor postcards",
            description="Paint three postcards with simple washes and a few easy brush tricks.",
            mode=Skill.Mode.IN_PERSON,
            location="Westlands library",
            availability="Weekend mornings",
            duration_minutes=90,
        )
        cls.python = Skill.objects.create(
            teacher=cls.tunde,
            category=cls.tech,
            title="Your first Python automation",
            description="Automate one boring weekly task with a short, friendly Python script.",
            mode=Skill.Mode.ONLINE,
            availability="Weekday evenings",
            duration_minutes=60,
        )

    def payload(self, **overrides):
        data = {
            "title": "Sourdough starter basics",
            "category": self.arts.pk,
            "level": "beginner",
            "mode": "online",
            "duration_minutes": 60,
            "availability": "Saturday afternoons",
            "location": "",
            "description": (
                "Bring a jar and some flour. We mix a starter from scratch, talk through "
                "feeding schedules and bake one small loaf together."
            ),
            "is_active": "on",
        }
        data.update(overrides)
        return data

    def test_add_skill_requires_login(self):
        response = self.client.get(reverse("add_skill"))
        self.assertRedirects(response, reverse("login") + "?next=" + reverse("add_skill"))
        response = self.client.post(reverse("add_skill"), self.payload())
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Skill.objects.filter(title="Sourdough starter basics").exists())

    def test_add_skill_form_renders(self):
        self.client.force_login(self.amina)
        response = self.client.get(reverse("add_skill"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/skill_form.html")
        self.assertEqual(response.context["mode"], "add")
        self.assertContains(response, 'data-skill-form')

    def test_add_skill_creates_skill_and_promotes_learner_role(self):
        self.client.force_login(self.amina)
        response = self.client.post(reverse("add_skill"), self.payload(), follow=True)
        skill = Skill.objects.get(title="Sourdough starter basics")
        self.assertRedirects(response, skill.get_absolute_url())
        self.assertEqual(skill.teacher, self.amina)
        self.assertEqual(skill.slug, "sourdough-starter-basics")
        self.assertEqual(skill.category, self.arts)
        self.assertTrue(skill.is_active)
        self.amina.refresh_from_db()
        self.assertEqual(self.amina.role, User.Role.BOTH)

        self.assertTrue(response.context["is_owner"])
        self.assertContains(response, "now live on the board")

    def test_add_skill_can_be_saved_as_unpublished(self):
        self.client.force_login(self.amina)
        data = self.payload(title="Draft photography walk", is_active="")
        del data["is_active"]
        response = self.client.post(reverse("add_skill"), data)
        skill = Skill.objects.get(title="Draft photography walk")
        self.assertRedirects(response, skill.get_absolute_url())
        self.assertFalse(skill.is_active)
        # The owner can still see their paused skill; the public cannot.
        self.client.logout()
        self.assertEqual(self.client.get(skill.get_absolute_url()).status_code, 404)

    def test_add_skill_in_person_requires_location(self):
        self.client.force_login(self.amina)
        response = self.client.post(
            reverse("add_skill"),
            self.payload(mode="in_person", location="", title="Market photography walk"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("location", response.context["form"].errors)
        self.assertContains(response, "Add a meeting place for in-person or hybrid sessions")
        self.assertFalse(Skill.objects.filter(title="Market photography walk").exists())

    def test_add_skill_validates_short_description_and_availability(self):
        self.client.force_login(self.amina)
        response = self.client.post(
            reverse("add_skill"),
            self.payload(title="Tiny class", description="Too short", availability="abc"),
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("description", form.errors)
        self.assertIn("availability", form.errors)
        self.assertFalse(Skill.objects.filter(title="Tiny class").exists())

    def test_add_skill_validates_duration_bounds(self):
        self.client.force_login(self.amina)
        for minutes in (10, 500):
            response = self.client.post(
                reverse("add_skill"),
                self.payload(title=f"Duration test {minutes}", duration_minutes=minutes),
            )
            self.assertEqual(response.status_code, 200)
            self.assertIn("duration_minutes", response.context["form"].errors)

    def test_add_skill_rejects_duplicate_title_for_same_teacher(self):
        self.client.force_login(self.tunde)
        response = self.client.post(
            reverse("add_skill"), self.payload(title="your first python automation")
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("title", response.context["form"].errors)
        self.assertContains(response, "already have a skill with this title")
        self.assertEqual(Skill.objects.filter(teacher=self.tunde).count(), 1)

        # A different teacher may reuse the title.
        self.client.force_login(self.maya)
        response = self.client.post(reverse("add_skill"), self.payload())
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Skill.objects.filter(teacher=self.maya, title="Sourdough starter basics").exists())

    def test_edit_skill_only_allowed_for_owner(self):
        url = reverse("edit_skill", kwargs={"slug": self.python.slug})
        self.assertEqual(self.client.get(url).status_code, 302)  # anonymous → login

        self.client.force_login(self.maya)
        self.assertEqual(self.client.get(url).status_code, 404)
        response = self.client.post(url, self.payload())
        self.assertEqual(response.status_code, 404)
        self.python.refresh_from_db()
        self.assertEqual(self.python.title, "Your first Python automation")

    def test_edit_skill_updates_fields_and_shows_message(self):
        self.client.force_login(self.tunde)
        url = reverse("edit_skill", kwargs={"slug": self.python.slug})
        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 200)
        self.assertEqual(get_response.context["mode"], "edit")

        response = self.client.post(
            url,
            self.payload(
                title="Python automation for busy weeks",
                mode="online",
                location="Nairobi CBD",  # cleared for online skills
                duration_minutes=120,
                category=self.tech.pk,
            ),
            follow=True,
        )
        self.assertRedirects(response, reverse("dashboard_skills"))
        self.python.refresh_from_db()
        self.assertEqual(self.python.title, "Python automation for busy weeks")
        self.assertEqual(self.python.slug, "your-first-python-automation")  # slug stays stable
        self.assertEqual(self.python.duration_minutes, 120)
        self.assertEqual(self.python.location, "")
        self.assertContains(response, "Changes to “Python automation for busy weeks” were saved.")

    def test_edit_skill_keeps_same_title_and_rejects_another_own_title(self):
        self.client.force_login(self.maya)
        url = reverse("edit_skill", kwargs={"slug": self.watercolor.slug})

        # Saving without changing the title is fine.
        response = self.client.post(url, self.payload(title="Beginner watercolor postcards"))
        self.assertEqual(response.status_code, 302)

        # Renaming it to another of Maya's titles is not.
        Skill.objects.create(
            teacher=self.maya,
            category=self.arts,
            title="Sketching people on the go",
            description="A practical session on quick urban sketches with a small sketchbook.",
            mode=Skill.Mode.ONLINE,
            availability="Weekday evenings",
            duration_minutes=45,
        )
        self.watercolor.refresh_from_db()
        response = self.client.post(
            reverse("edit_skill", kwargs={"slug": self.watercolor.slug}),
            self.payload(title="Sketching people on the go"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("title", response.context["form"].errors)
        self.watercolor.refresh_from_db()
        self.assertEqual(self.watercolor.title, "Beginner watercolor postcards")

    def test_edit_skill_switch_to_in_person_requires_location(self):
        self.client.force_login(self.tunde)
        response = self.client.post(
            reverse("edit_skill", kwargs={"slug": self.python.slug}),
            self.payload(title="Your first Python automation", mode="hybrid", location=""),
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("location", response.context["form"].errors)
        self.python.refresh_from_db()
        self.assertEqual(self.python.mode, Skill.Mode.ONLINE)

    def test_delete_skill_requires_owner_and_post(self):
        url = reverse("delete_skill", kwargs={"slug": self.python.slug})

        self.assertEqual(self.client.get(url).status_code, 302)  # anonymous redirect

        self.client.force_login(self.tunde)
        self.assertEqual(self.client.get(url).status_code, 405)

        self.client.force_login(self.maya)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertTrue(Skill.objects.filter(pk=self.python.pk).exists())

        self.client.force_login(self.tunde)
        response = self.client.post(url, follow=True)
        self.assertRedirects(response, reverse("dashboard_skills"))
        self.assertFalse(Skill.objects.filter(pk=self.python.pk).exists())
        self.assertContains(response, "was deleted from your skills")

    def test_deleting_skill_cascades_its_bookings(self):
        make_booking(skill=self.python, learner=self.amina)
        self.client.force_login(self.tunde)
        self.client.post(reverse("delete_skill", kwargs={"slug": self.python.slug}))
        self.assertEqual(Booking.objects.count(), 0)

    def test_skill_form_without_teacher_only_checks_other_rules(self):
        form = SkillForm(
            data=self.payload(
                mode="in_person", location="", title="A valid but unowned title"
            )
        )
        self.assertFalse(form.is_valid())
        self.assertIn("location", form.errors)
        self.assertNotIn("title", form.errors)

    def test_skill_form_clears_location_for_online_skills(self):
        form = SkillForm(data=self.payload(location="Somewhere"), teacher=self.amina)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["location"], "")


@FAST_HASHER
class BookingFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tech = Category.objects.create(name="Technology & Code", icon="💻", tone="cobalt")
        cls.arts = Category.objects.create(name="Creative Arts", icon="🎨", tone="coral")
        cls.tunde = make_user("tunde", first_name="Tunde", last_name="Balogun", role=User.Role.TEACHER)
        cls.maya = make_user("maya", first_name="Maya", last_name="Chen", role=User.Role.TEACHER)
        cls.amina = make_user("amina", first_name="Amina", last_name="Okafor", role=User.Role.LEARNER)
        cls.brian = make_user("brian", first_name="Brian", last_name="Otieno", role=User.Role.LEARNER)
        cls.skill = Skill.objects.create(
            teacher=cls.tunde,
            category=cls.tech,
            title="Your first Python automation",
            description="Automate one boring weekly task with a short, friendly Python script.",
            mode=Skill.Mode.ONLINE,
            availability="Weekday evenings",
            duration_minutes=60,
        )
        cls.paused = Skill.objects.create(
            teacher=cls.tunde,
            category=cls.tech,
            title="Paused machine learning lab",
            description="A paused lab that must not accept any new learning requests.",
            mode=Skill.Mode.ONLINE,
            availability="Weekends",
            duration_minutes=90,
            is_active=False,
        )

    def payload(self, **overrides):
        data = {
            "preferred_date": (timezone.localdate() + timedelta(days=7)).isoformat(),
            "preferred_time": "18:30",
            "message": "I download invoices weekly and would like to tidy them with a small script.",
        }
        data.update(overrides)
        return data

    # ---- Creating requests ----------------------------------------------
    def test_booking_page_requires_login(self):
        url = reverse("book_skill", kwargs={"slug": self.skill.slug})
        response = self.client.get(url)
        self.assertRedirects(response, reverse("login") + "?next=" + url)

    def test_booking_page_renders_with_default_date(self):
        self.client.force_login(self.amina)
        response = self.client.get(reverse("book_skill", kwargs={"slug": self.skill.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/booking_form.html")
        self.assertEqual(response.context["skill"], self.skill)
        self.assertEqual(
            response.context["form"].initial["preferred_date"],
            timezone.localdate() + timedelta(days=1),
        )
        self.assertContains(response, "Your first Python automation")

    def test_learner_can_create_booking(self):
        self.client.force_login(self.amina)
        response = self.client.post(
            reverse("book_skill", kwargs={"slug": self.skill.slug}), self.payload(), follow=True
        )
        self.assertRedirects(response, reverse("dashboard") + "#sent")
        booking = Booking.objects.get()
        self.assertEqual(booking.skill, self.skill)
        self.assertEqual(booking.learner, self.amina)
        self.assertEqual(booking.teacher, self.tunde)
        self.assertEqual(booking.status, Booking.Status.PENDING)
        self.assertEqual(booking.preferred_time, time(18, 30))
        self.assertContains(response, "Request sent to Tunde Balogun")
        self.assertContains(response, "Your first Python automation")
        self.assertContains(response, reverse("booking_action", kwargs={"pk": booking.pk, "action": "cancel"}))

    def test_booking_validation_errors_are_shown(self):
        self.client.force_login(self.amina)
        url = reverse("book_skill", kwargs={"slug": self.skill.slug})

        empty = self.client.post(url, {})
        self.assertEqual(empty.status_code, 200)
        self.assertIn("preferred_date", empty.context["form"].errors)
        self.assertIn("preferred_time", empty.context["form"].errors)
        self.assertIn("message", empty.context["form"].errors)

        past = self.client.post(
            url,
            self.payload(preferred_date=(timezone.localdate() - timedelta(days=1)).isoformat()),
        )
        self.assertIn("preferred_date", past.context["form"].errors)
        self.assertContains(past, "Choose today or a later date")

        too_far = self.client.post(
            url,
            self.payload(preferred_date=(timezone.localdate() + timedelta(days=200)).isoformat()),
        )
        self.assertIn("preferred_date", too_far.context["form"].errors)
        self.assertContains(too_far, "within the next 6 months")

        short = self.client.post(url, self.payload(message="help me"))
        self.assertIn("message", short.context["form"].errors)
        self.assertContains(short, "at least 15 characters")

        self.assertEqual(Booking.objects.count(), 0)

    def test_booking_own_skill_is_blocked(self):
        self.client.force_login(self.tunde)
        url = reverse("book_skill", kwargs={"slug": self.skill.slug})
        response = self.client.get(url, follow=True)
        self.assertRedirects(response, self.skill.get_absolute_url())
        self.assertContains(response, "This is your own skill, so there is nothing to request.")
        self.client.post(url, self.payload())
        self.assertEqual(Booking.objects.count(), 0)

    def test_booking_paused_skill_is_blocked(self):
        self.client.force_login(self.amina)
        url = reverse("book_skill", kwargs={"slug": self.paused.slug})
        response = self.client.get(url)
        self.assertRedirects(
            response, reverse("skill_detail", kwargs={"slug": self.paused.slug}), fetch_redirect_response=False
        )
        self.client.post(url, self.payload())
        self.assertEqual(Booking.objects.count(), 0)

    def test_duplicate_open_booking_is_blocked_in_the_view(self):
        self.client.force_login(self.amina)
        url = reverse("book_skill", kwargs={"slug": self.skill.slug})
        self.client.post(url, self.payload())
        self.assertEqual(Booking.objects.count(), 1)

        again = self.client.post(url, self.payload(), follow=True)
        self.assertRedirects(again, reverse("dashboard") + "#sent")
        self.assertContains(again, "You already have a pending request")
        self.assertEqual(Booking.objects.count(), 1)

    def test_rebooking_is_allowed_after_cancellation(self):
        self.client.force_login(self.amina)
        url = reverse("book_skill", kwargs={"slug": self.skill.slug})
        self.client.post(url, self.payload())
        booking = Booking.objects.get()
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status"])

        response = self.client.post(url, self.payload())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Booking.objects.count(), 2)

    def test_booking_form_detects_existing_open_request(self):
        make_booking(skill=self.skill, learner=self.amina)
        form = BookingForm(data=self.payload(), skill=self.skill, learner=self.amina)
        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)
        self.assertIn("already have an open request", str(form.errors))

    def test_booking_unknown_skill_returns_404(self):
        self.client.force_login(self.amina)
        response = self.client.get(reverse("book_skill", kwargs={"slug": "no-such-skill"}))
        self.assertEqual(response.status_code, 404)

    # ---- Status transitions --------------------------------------------
    def test_teacher_accepts_pending_request(self):
        booking = make_booking(skill=self.skill, learner=self.amina)
        self.client.force_login(self.tunde)
        response = self.client.post(
            reverse("booking_action", kwargs={"pk": booking.pk, "action": "accept"}), follow=True
        )
        self.assertRedirects(response, reverse("dashboard") + "#requests")
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.ACCEPTED)
        self.assertContains(response, "Request accepted")
        self.assertContains(response, "Mark completed")

    def test_teacher_declines_pending_request(self):
        booking = make_booking(skill=self.skill, learner=self.amina)
        self.client.force_login(self.tunde)
        response = self.client.post(
            reverse("booking_action", kwargs={"pk": booking.pk, "action": "decline"}), follow=True
        )
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.DECLINED)
        self.assertContains(response, "was declined")

    def test_teacher_completes_accepted_request(self):
        booking = make_booking(skill=self.skill, learner=self.amina, status=Booking.Status.ACCEPTED)
        self.client.force_login(self.tunde)
        response = self.client.post(
            reverse("booking_action", kwargs={"pk": booking.pk, "action": "complete"}), follow=True
        )
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.COMPLETED)
        self.assertContains(response, "marked as completed")

    def test_teacher_cannot_complete_a_pending_request(self):
        booking = make_booking(skill=self.skill, learner=self.amina)
        self.client.force_login(self.tunde)
        response = self.client.post(
            reverse("booking_action", kwargs={"pk": booking.pk, "action": "complete"}), follow=True
        )
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.PENDING)
        self.assertContains(response, "is already pending")
        self.assertContains(response, "no longer available")

    def test_teacher_cannot_decline_or_accept_an_already_accepted_request(self):
        booking = make_booking(skill=self.skill, learner=self.amina, status=Booking.Status.ACCEPTED)
        self.client.force_login(self.tunde)
        for action in ("accept", "decline"):
            response = self.client.post(
                reverse("booking_action", kwargs={"pk": booking.pk, "action": action}), follow=True
            )
            self.assertContains(response, "is already accepted")
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.ACCEPTED)

    def test_teacher_actions_are_forbidden_for_other_users(self):
        booking = make_booking(skill=self.skill, learner=self.amina)
        urls = [
            reverse("booking_action", kwargs={"pk": booking.pk, "action": action})
            for action in ("accept", "decline", "complete")
        ]
        for user in (self.amina, self.brian, self.maya):
            self.client.force_login(user)
            for url in urls:
                response = self.client.post(url)
                self.assertEqual(response.status_code, 403, f"{user.username} {url}")
                self.assertTemplateUsed(response, "403.html")
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.PENDING)

    def test_learner_cancels_pending_and_accepted_requests(self):
        pending = make_booking(skill=self.skill, learner=self.amina)
        self.client.force_login(self.amina)
        response = self.client.post(
            reverse("booking_action", kwargs={"pk": pending.pk, "action": "cancel"}), follow=True
        )
        self.assertRedirects(response, reverse("dashboard") + "#sent")
        pending.refresh_from_db()
        self.assertEqual(pending.status, Booking.Status.CANCELLED)
        self.assertContains(response, "was cancelled")

        pending.status = Booking.Status.ACCEPTED
        pending.save(update_fields=["status"])
        self.client.post(
            reverse("booking_action", kwargs={"pk": pending.pk, "action": "cancel"})
        )
        pending.refresh_from_db()
        self.assertEqual(pending.status, Booking.Status.CANCELLED)

    def test_learner_cannot_cancel_declined_request(self):
        booking = make_booking(skill=self.skill, learner=self.amina, status=Booking.Status.DECLINED)
        self.client.force_login(self.amina)
        response = self.client.post(
            reverse("booking_action", kwargs={"pk": booking.pk, "action": "cancel"}), follow=True
        )
        self.assertContains(response, "is already declined")
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.DECLINED)

    def test_learner_cancel_is_forbidden_for_other_users(self):
        booking = make_booking(skill=self.skill, learner=self.amina)
        url = reverse("booking_action", kwargs={"pk": booking.pk, "action": "cancel"})
        for user in (self.brian, self.tunde):
            self.client.force_login(user)
            response = self.client.post(url)
            self.assertEqual(response.status_code, 403)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.PENDING)

    def test_booking_action_rejects_get_unknown_action_and_missing_booking(self):
        booking = make_booking(skill=self.skill, learner=self.amina)
        self.client.force_login(self.tunde)
        self.assertEqual(
            self.client.get(
                reverse("booking_action", kwargs={"pk": booking.pk, "action": "accept"})
            ).status_code,
            405,
        )
        self.assertEqual(
            self.client.post(
                reverse("booking_action", kwargs={"pk": booking.pk, "action": "explode"})
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                reverse("booking_action", kwargs={"pk": 999999, "action": "accept"})
            ).status_code,
            404,
        )

    def test_booking_action_requires_login(self):
        booking = make_booking(skill=self.skill, learner=self.amina)
        response = self.client.post(
            reverse("booking_action", kwargs={"pk": booking.pk, "action": "accept"})
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(reverse("login")))

    # ---- Dashboards -----------------------------------------------------
    def test_teacher_dashboard_groups_received_requests(self):
        pending = make_booking(skill=self.skill, learner=self.amina)
        accepted = make_booking(
            skill=self.skill, learner=self.brian, status=Booking.Status.ACCEPTED, days=3, hour=10
        )
        completed = make_booking(
            skill=self.skill, learner=self.brian, status=Booking.Status.COMPLETED, days=-2
        )
        declined = make_booking(
            skill=self.skill, learner=self.amina, status=Booking.Status.DECLINED, days=-1
        )
        self.client.force_login(self.tunde)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["pending_received"]), [pending])
        self.assertEqual(list(response.context["accepted_received"]), [accepted])
        self.assertEqual(
            set(response.context["received_history"]), {completed, declined}
        )
        self.assertEqual(len(response.context["upcoming"]), 1)
        self.assertEqual(response.context["upcoming"][0]["booking"], accepted)
        self.assertEqual(response.context["upcoming"][0]["role"], "teaching")
        stats = response.context["stats"]
        self.assertEqual(stats["pending_received"], 1)
        self.assertEqual(stats["upcoming"], 1)
        self.assertEqual(stats["completed"], 1)
        self.assertEqual(stats["total_skills"], 2)
        self.assertEqual(stats["active_skills"], 1)
        self.assertEqual(response.context["pending_requests_count"], 1)

    def test_learner_dashboard_groups_sent_requests_and_upcoming(self):
        pending = make_booking(skill=self.skill, learner=self.amina)
        self.client.force_login(self.amina)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["sent_open"]), [pending])
        self.assertEqual(list(response.context["sent_history"]), [])
        self.assertEqual(response.context["upcoming"], [])
        self.assertEqual(response.context["pending_requests_count"], 0)

        pending.status = Booking.Status.ACCEPTED
        pending.save(update_fields=["status"])
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(len(response.context["upcoming"]), 1)
        self.assertEqual(response.context["upcoming"][0]["role"], "learning")
        self.assertEqual(response.context["stats"]["upcoming"], 1)
        self.assertEqual(response.context["stats"]["completed"], 0)

    def test_learner_with_past_accepted_booking_has_no_upcoming_entry(self):
        accepted = make_booking(
            skill=self.skill, learner=self.amina, status=Booking.Status.ACCEPTED, days=-1
        )
        self.client.force_login(self.amina)
        response = self.client.get(reverse("dashboard"))
        self.assertIn(accepted, response.context["sent_open"])
        self.assertEqual(response.context["upcoming"], [])
        self.assertEqual(response.context["stats"]["upcoming"], 0)

    def test_manage_skills_page_lists_own_skills_and_counts(self):
        self.client.force_login(self.tunde)
        response = self.client.get(reverse("dashboard_skills"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_count"], 1)
        self.assertEqual(response.context["paused_count"], 1)
        self.assertEqual(
            {skill.title for skill in response.context["skills"]},
            {"Your first Python automation", "Paused machine learning lab"},
        )
        self.assertNotContains(response, "Beginner watercolor postcards")

    def test_dashboard_requires_login(self):
        for name in ("dashboard", "dashboard_skills"):
            response = self.client.get(reverse(name))
            self.assertTrue(response["Location"].startswith(reverse("login")), name)


@FAST_HASHER
class ProfileTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.amina = make_user(
            "amina", email="amina@example.com", first_name="Amina", last_name="Okafor", location="Nairobi"
        )
        cls.brian = make_user("brian", email="brian@example.com", first_name="Brian", last_name="Otieno")

    def payload(self, **overrides):
        data = {
            "first_name": "Amina",
            "last_name": "Okafor",
            "email": "amina@example.com",
            "role": "both",
            "location": "Mombasa",
            "bio": "I teach spreadsheets and I am learning to paint.",
        }
        data.update(overrides)
        return data

    def test_profile_requires_login(self):
        response = self.client.get(reverse("profile"))
        self.assertTrue(response["Location"].startswith(reverse("login")))

    def test_profile_updates_and_redirects(self):
        self.client.force_login(self.amina)
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/profile.html")

        response = self.client.post(
            reverse("profile"),
            self.payload(email="Amina.New@Example.com", first_name="  Amina  "),
            follow=True,
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.amina.refresh_from_db()
        self.assertEqual(self.amina.email, "amina.new@example.com")
        self.assertEqual(self.amina.first_name, "Amina")
        self.assertEqual(self.amina.location, "Mombasa")
        self.assertEqual(self.amina.role, User.Role.BOTH)
        self.assertContains(response, "Your profile was updated.")

    def test_profile_rejects_email_used_by_another_account(self):
        self.client.force_login(self.amina)
        response = self.client.post(reverse("profile"), self.payload(email="BRIAN@example.com"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["form"].errors)
        self.assertContains(response, "Another account already uses this email address")
        self.amina.refresh_from_db()
        self.assertEqual(self.amina.email, "amina@example.com")

    def test_profile_rejects_short_names_and_long_bio(self):
        self.client.force_login(self.amina)
        response = self.client.post(
            reverse("profile"),
            self.payload(first_name="A", last_name="O", bio="x" * 501),
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("first_name", form.errors)
        self.assertIn("last_name", form.errors)
        self.assertIn("bio", form.errors)

    def test_profile_form_allows_own_email_and_strips_bio(self):
        form = ProfileForm(
            data=self.payload(bio="  Hello there.  "),
            instance=self.amina,
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["email"], "amina@example.com")
        self.assertEqual(form.cleaned_data["bio"], "Hello there.")


@FAST_HASHER
class AdminAndErrorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = make_user(
            "admin", email="admin@example.com", is_staff=True, is_superuser=True
        )
        cls.cat = Category.objects.create(name="Everyday Life", icon="🌿", tone="sky")
        cls.teacher = make_user("maya", email="maya@example.com", role=User.Role.TEACHER)
        cls.skill = Skill.objects.create(
            teacher=cls.teacher,
            category=cls.cat,
            title="Home electrical safety check",
            description="Learn how to test sockets, spot warning signs and stay safe at home.",
            mode=Skill.Mode.ONLINE,
            availability="Weekends",
            duration_minutes=45,
        )

    def test_admin_requires_staff_login(self):
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response["Location"])

        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)

    def test_admin_pages_load_for_superuser(self):
        self.client.force_login(self.admin)
        pages = [
            reverse("admin:index"),
            reverse("admin:core_user_changelist"),
            reverse("admin:core_user_add"),
            reverse("admin:core_user_change", args=[self.teacher.pk]),
            reverse("admin:core_category_changelist"),
            reverse("admin:core_skill_changelist"),
            reverse("admin:core_skill_change", args=[self.skill.pk]),
            reverse("admin:core_booking_changelist"),
            reverse("admin:core_booking_add"),
        ]
        for url in pages:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)

    def test_admin_skill_actions_publish_and_pause(self):
        self.client.force_login(self.admin)
        url = reverse("admin:core_skill_changelist")
        response = self.client.post(
            url, {"action": "pause_skills", "_selected_action": [self.skill.pk]}, follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.skill.refresh_from_db()
        self.assertFalse(self.skill.is_active)

        self.client.post(
            url, {"action": "publish_skills", "_selected_action": [self.skill.pk]}, follow=True
        )
        self.skill.refresh_from_db()
        self.assertTrue(self.skill.is_active)

    def test_custom_404_page(self):
        response = self.client.get("/definitely-not-a-real-page/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")

    def test_favicon_redirects_to_svg_icon(self):
        response = self.client.get("/favicon.ico")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/static/img/favicon.svg")
