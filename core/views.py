"""Views for SkillBridge — pages, authentication, skill CRUD and bookings."""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import BookingForm, LoginForm, ProfileForm, RegisterForm, SkillForm
from .models import Booking, Category, Skill, User

SKILLS_PER_PAGE = 9


def _safe_next_url(request, target: str | None) -> str:
    """Return target only when it is a safe, local redirect destination."""
    if not target:
        return ""
    if url_has_allowed_host_and_scheme(
        target,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return target
    return ""


def _public_skills():
    """Skills that are published and belong to an active member."""
    return Skill.objects.filter(is_active=True, teacher__is_active=True)


def home(request):
    featured_skills = list(
        _public_skills()
        .select_related("teacher", "category")
        .order_by("-created_at")[:6]
    )
    categories = list(
        Category.objects.annotate(
            public_skill_count=Count(
                "skills",
                filter=Q(skills__is_active=True, skills__teacher__is_active=True),
            )
        ).order_by("-public_skill_count", "name")
    )
    stats = {
        "skills": _public_skills().count(),
        "teachers": _public_skills().values("teacher_id").distinct().count(),
        "members": User.objects.filter(is_active=True).count(),
        "completed": Booking.objects.filter(status=Booking.Status.COMPLETED).count(),
    }
    return render(
        request,
        "core/home.html",
        {
            "featured_skills": featured_skills,
            "categories": categories,
            "stats": stats,
        },
    )


def about(request):
    stats = {
        "skills": _public_skills().count(),
        "members": User.objects.filter(is_active=True).count(),
        "categories": Category.objects.count(),
        "completed": Booking.objects.filter(status=Booking.Status.COMPLETED).count(),
    }
    return render(request, "core/about.html", {"stats": stats})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    next_url = request.POST.get("next") or request.GET.get("next") or ""
    next_url = _safe_next_url(request, next_url)

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(
                request,
                f"Welcome to SkillBridge, {user.first_name}! Your account is ready.",
            )
            return redirect(next_url or "dashboard")
    else:
        form = RegisterForm()

    return render(request, "core/register.html", {"form": form, "next": next_url})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    next_url = request.POST.get("next") or request.GET.get("next") or ""
    next_url = _safe_next_url(request, next_url)

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if request.POST.get("remember_me"):
                request.session.set_expiry(1209600)  # two weeks
            else:
                request.session.set_expiry(0)  # until the browser closes
            first_name = user.first_name.strip() or user.username
            messages.success(request, f"Welcome back, {first_name}!")
            return redirect(next_url or "dashboard")
    else:
        form = LoginForm(request)

    return render(request, "core/login.html", {"form": form, "next": next_url})


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "You are signed out. See you next time.")
    return redirect("home")


def skills_list(request):
    skills = _public_skills().select_related("teacher", "category")

    query = request.GET.get("q", "").strip()[:100]
    category_slug = request.GET.get("category", "").strip()
    level = request.GET.get("level", "").strip()
    mode = request.GET.get("mode", "").strip()
    sort = request.GET.get("sort", "newest").strip()

    if query:
        skills = skills.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(teacher__first_name__icontains=query)
            | Q(teacher__last_name__icontains=query)
            | Q(teacher__username__icontains=query)
            | Q(category__name__icontains=query)
        )

    active_category = None
    if category_slug:
        active_category = Category.objects.filter(slug=category_slug).first()
        if active_category:
            skills = skills.filter(category=active_category)
        else:
            category_slug = ""

    valid_levels = {value for value, _label in Skill.Level.choices}
    if level not in valid_levels:
        level = ""
    else:
        skills = skills.filter(level=level)

    valid_modes = {value for value, _label in Skill.Mode.choices}
    if mode not in valid_modes:
        mode = ""
    else:
        skills = skills.filter(mode=mode)

    sort_options = {
        "newest": ("-created_at", "title"),
        "title": ("title",),
        "shortest": ("duration_minutes", "title"),
        "longest": ("-duration_minutes", "title"),
    }
    if sort not in sort_options:
        sort = "newest"
    skills = skills.order_by(*sort_options[sort])

    paginator = Paginator(skills, SKILLS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("page"))
    categories = Category.objects.annotate(
        public_skill_count=Count(
            "skills",
            filter=Q(skills__is_active=True, skills__teacher__is_active=True),
        )
    ).order_by("name")

    context = {
        "page_obj": page_obj,
        "skills": page_obj.object_list,
        "total_count": paginator.count,
        "categories": categories,
        "board_total": _public_skills().count(),
        "active_category": active_category,
        "selected_category": category_slug,
        "q": query,
        "selected_level": level,
        "selected_mode": mode,
        "sort": sort,
        "levels": Skill.Level.choices,
        "modes": Skill.Mode.choices,
        "has_filters": bool(query or active_category or level or mode),
    }
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return render(request, "partials/skill_grid.html", context)
    return render(request, "core/skills_list.html", context)


def skill_detail(request, slug):
    skill = get_object_or_404(
        Skill.objects.select_related("teacher", "category"),
        slug=slug,
    )
    is_owner = request.user.is_authenticated and request.user.id == skill.teacher_id
    if not skill.is_active and not is_owner and not request.user.is_staff:
        raise Http404("That skill is not on the board.")

    related_skills = list(
        _public_skills()
        .filter(category=skill.category)
        .exclude(pk=skill.pk)
        .select_related("teacher", "category")
        .order_by("-created_at")[:3]
    )

    has_open_booking = False
    if request.user.is_authenticated:
        has_open_booking = Booking.objects.filter(
            skill=skill,
            learner=request.user,
            status__in=Booking.ACTIVE_STATUSES,
        ).exists()

    teacher = skill.teacher
    teacher_stats = {
        "active_skills": Skill.objects.filter(teacher=teacher, is_active=True).count(),
        "completed_sessions": Booking.objects.filter(
            teacher=teacher,
            status=Booking.Status.COMPLETED,
        ).count(),
    }

    return render(
        request,
        "core/skill_detail.html",
        {
            "skill": skill,
            "is_owner": is_owner,
            "has_open_booking": has_open_booking,
            "related_skills": related_skills,
            "teacher_stats": teacher_stats,
        },
    )


@login_required
def add_skill(request):
    if request.method == "POST":
        form = SkillForm(request.POST, teacher=request.user)
        if form.is_valid():
            skill = form.save(commit=False)
            skill.teacher = request.user
            skill.save()
            if request.user.role == User.Role.LEARNER:
                request.user.role = User.Role.BOTH
                request.user.save(update_fields=["role"])
            messages.success(request, f"“{skill.title}” is now live on the board.")
            return redirect("skill_detail", slug=skill.slug)
    else:
        form = SkillForm(teacher=request.user)

    return render(
        request,
        "core/skill_form.html",
        {"form": form, "mode": "add"},
    )


@login_required
def edit_skill(request, slug):
    skill = get_object_or_404(Skill, slug=slug, teacher=request.user)

    if request.method == "POST":
        form = SkillForm(request.POST, instance=skill, teacher=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, f"Changes to “{skill.title}” were saved.")
            return redirect("dashboard_skills")
    else:
        form = SkillForm(instance=skill, teacher=request.user)

    return render(
        request,
        "core/skill_form.html",
        {"form": form, "skill": skill, "mode": "edit"},
    )


@login_required
@require_POST
def delete_skill(request, slug):
    skill = get_object_or_404(Skill, slug=slug, teacher=request.user)
    title = skill.title
    skill.delete()
    messages.success(request, f"“{title}” was deleted from your skills.")
    return redirect("dashboard_skills")


@login_required
def book_skill(request, slug):
    skill = get_object_or_404(
        Skill.objects.select_related("teacher", "category"),
        slug=slug,
    )

    if not skill.is_active:
        messages.error(request, "This skill is paused and is not taking new requests.")
        return redirect("skill_detail", slug=skill.slug)

    if skill.teacher_id == request.user.id:
        messages.info(request, "This is your own skill, so there is nothing to request.")
        return redirect("skill_detail", slug=skill.slug)

    existing = Booking.objects.filter(
        skill=skill,
        learner=request.user,
        status__in=Booking.ACTIVE_STATUSES,
    ).first()
    if existing:
        messages.info(
            request,
            f"You already have a {existing.get_status_display().lower()} request for “{skill.title}”.",
        )
        return redirect(reverse("dashboard") + "#sent")

    if request.method == "POST":
        form = BookingForm(request.POST, skill=skill, learner=request.user)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.skill = skill
            booking.learner = request.user
            booking.teacher = skill.teacher
            booking.status = Booking.Status.PENDING
            try:
                booking.save()
            except IntegrityError:
                form.add_error(
                    None,
                    "You already have an open request for this skill. Check your dashboard.",
                )
            else:
                messages.success(
                    request,
                    f"Request sent to {skill.teacher.display_name}. "
                    "You will see their response in your dashboard.",
                )
                return redirect(reverse("dashboard") + "#sent")
    else:
        form = BookingForm(skill=skill, learner=request.user)

    return render(
        request,
        "core/booking_form.html",
        {"form": form, "skill": skill},
    )


@login_required
def dashboard(request):
    today = timezone.localdate()

    my_skills = list(
        Skill.objects.filter(teacher=request.user)
        .select_related("category")
        .annotate(
            total_bookings=Count("bookings"),
            pending_bookings=Count(
                "bookings", filter=Q(bookings__status=Booking.Status.PENDING)
            ),
            accepted_bookings=Count(
                "bookings", filter=Q(bookings__status=Booking.Status.ACCEPTED)
            ),
        )
        .order_by("-is_active", "-created_at")
    )
    received = list(
        Booking.objects.filter(teacher=request.user)
        .select_related("skill", "skill__category", "learner")
        .order_by("-created_at")
    )
    sent = list(
        Booking.objects.filter(learner=request.user)
        .select_related("skill", "skill__category", "teacher")
        .order_by("-created_at")
    )

    pending_received = [b for b in received if b.status == Booking.Status.PENDING]
    accepted_received = sorted(
        (b for b in received if b.status == Booking.Status.ACCEPTED),
        key=lambda b: (b.preferred_date, b.preferred_time),
    )
    received_history = [
        b
        for b in received
        if b.status in {Booking.Status.DECLINED, Booking.Status.COMPLETED, Booking.Status.CANCELLED}
    ]
    sent_open = [b for b in sent if b.is_open]
    sent_history = [b for b in sent if not b.is_open]

    upcoming = []
    for booking in accepted_received:
        if booking.preferred_date >= today:
            upcoming.append({"booking": booking, "role": "teaching"})
    for booking in sent_open:
        if booking.status == Booking.Status.ACCEPTED and booking.preferred_date >= today:
            upcoming.append({"booking": booking, "role": "learning"})
    upcoming.sort(key=lambda item: (item["booking"].preferred_date, item["booking"].preferred_time))

    completed_count = Booking.objects.filter(
        Q(teacher=request.user) | Q(learner=request.user),
        status=Booking.Status.COMPLETED,
    ).count()

    context = {
        "today": today,
        "my_skills": my_skills,
        "pending_received": pending_received,
        "accepted_received": accepted_received,
        "received_history": received_history,
        "sent_open": sent_open,
        "sent_history": sent_history,
        "upcoming": upcoming,
        "stats": {
            "active_skills": sum(1 for skill in my_skills if skill.is_active),
            "total_skills": len(my_skills),
            "pending_received": len(pending_received),
            "upcoming": len(upcoming),
            "completed": completed_count,
        },
    }
    return render(request, "core/dashboard.html", context)


@login_required
def dashboard_skills(request):
    skills = list(
        Skill.objects.filter(teacher=request.user)
        .select_related("category")
        .annotate(
            total_bookings=Count("bookings"),
            pending_bookings=Count(
                "bookings", filter=Q(bookings__status=Booking.Status.PENDING)
            ),
            accepted_bookings=Count(
                "bookings", filter=Q(bookings__status=Booking.Status.ACCEPTED)
            ),
        )
        .order_by("-is_active", "-created_at")
    )
    return render(
        request,
        "core/dashboard_skills.html",
        {
            "skills": skills,
            "active_count": sum(1 for skill in skills if skill.is_active),
            "paused_count": sum(1 for skill in skills if not skill.is_active),
        },
    )


@login_required
def profile_view(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile was updated.")
            return redirect("dashboard")
    else:
        form = ProfileForm(instance=request.user)
    return render(request, "core/profile.html", {"form": form})


@login_required
@require_POST
def booking_action(request, pk, action):
    transitions = {
        "accept": {
            "from": (Booking.Status.PENDING,),
            "to": Booking.Status.ACCEPTED,
            "role": "teacher",
        },
        "decline": {
            "from": (Booking.Status.PENDING,),
            "to": Booking.Status.DECLINED,
            "role": "teacher",
        },
        "complete": {
            "from": (Booking.Status.ACCEPTED,),
            "to": Booking.Status.COMPLETED,
            "role": "teacher",
        },
        "cancel": {
            "from": (Booking.Status.PENDING, Booking.Status.ACCEPTED),
            "to": Booking.Status.CANCELLED,
            "role": "learner",
        },
    }
    if action not in transitions:
        raise Http404("Unknown booking action.")

    rule = transitions[action]

    with transaction.atomic():
        booking = get_object_or_404(
            Booking.objects.select_for_update().select_related("skill", "learner", "teacher"),
            pk=pk,
        )

        if rule["role"] == "teacher" and booking.teacher_id != request.user.id:
            raise PermissionDenied("Only the teacher who posted this skill can respond to its requests.")
        if rule["role"] == "learner" and booking.learner_id != request.user.id:
            raise PermissionDenied("Only the learner who sent this request can cancel it.")
        if booking.status not in rule["from"]:
            messages.error(
                request,
                f"“{booking.skill.title}” is already {booking.get_status_display().lower()}, "
                "so that action is no longer available.",
            )
            anchor = "requests" if rule["role"] == "teacher" else "sent"
            return redirect(reverse("dashboard") + f"#{anchor}")

        booking.status = rule["to"]
        booking.save(update_fields=["status", "updated_at"])

    if action == "accept":
        messages.success(
            request,
            f"Request accepted. {booking.learner.display_name} will see the session "
            "in their dashboard as accepted.",
        )
        anchor = "requests"
    elif action == "decline":
        messages.success(
            request,
            f"Request from {booking.learner.display_name} was declined.",
        )
        anchor = "requests"
    elif action == "complete":
        messages.success(
            request,
            f"Session with {booking.learner.display_name} marked as completed. Nice work!",
        )
        anchor = "requests"
    else:
        messages.success(
            request,
            f"Your request for “{booking.skill.title}” was cancelled.",
        )
        anchor = "sent"

    return redirect(reverse("dashboard") + f"#{anchor}")


def permission_denied_view(request, exception=None):
    return render(request, "403.html", status=403)


def page_not_found_view(request, exception=None):
    return render(request, "404.html", status=404)


def server_error_view(request):
    return render(request, "500.html", status=500)
