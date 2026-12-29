"""Database models for SkillBridge.

Relationships
-------------
User 1 ──< Skill >── 1 Category      (a user teaches many skills; a category groups many skills)
User 1 ──< Booking >── 1 User        (learner and teacher on each learning request)
Skill 1 ──< Booking                  (each request belongs to one skill)
"""

from datetime import timedelta

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator, MaxValueValidator, MinLengthValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from .utils import unique_slugify


class User(AbstractUser):
    """Custom user model with a SkillBridge profile and role."""

    class Role(models.TextChoices):
        LEARNER = "learner", "Mostly here to learn"
        TEACHER = "teacher", "Mostly here to teach"
        BOTH = "both", "Teach and learn"

    email = models.EmailField("email address", unique=True)
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.BOTH,
        help_text="This shapes your dashboard suggestions. You can always teach and learn.",
    )
    bio = models.TextField(
        blank=True,
        max_length=500,
        help_text="A short introduction shown on your skills and booking requests.",
    )
    location = models.CharField(
        max_length=100,
        blank=True,
        help_text="City or area, e.g. Nairobi or Remote.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self) -> str:
        return self.username

    @property
    def display_name(self) -> str:
        full_name = self.get_full_name().strip()
        return full_name or self.username

    @property
    def initials(self) -> str:
        if self.first_name and self.last_name:
            return f"{self.first_name[0]}{self.last_name[0]}".upper()
        if self.first_name:
            return self.first_name[:2].upper()
        return self.username[:2].upper()

    @property
    def avatar_tone(self) -> str:
        tones = ("cobalt", "lime", "lilac", "coral", "sky", "sun")
        seed = sum(ord(char) for char in self.username)
        return tones[seed % len(tones)]

    @property
    def skills_shared_count(self) -> int:
        return self.skills_taught.filter(is_active=True).count()


class Category(models.Model):
    """A group of related skills, e.g. Music, Technology, Languages."""

    class Tone(models.TextChoices):
        COBALT = "cobalt", "Cobalt"
        LIME = "lime", "Lime"
        LILAC = "lilac", "Lilac"
        CORAL = "coral", "Coral"
        SKY = "sky", "Sky"
        SUN = "sun", "Sun"

    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True)
    description = models.CharField(
        max_length=180,
        blank=True,
        help_text="One line describing what belongs in this category.",
    )
    icon = models.CharField(
        max_length=8,
        default="✨",
        help_text="A single emoji shown on category tags.",
    )
    tone = models.CharField(max_length=10, choices=Tone.choices, default=Tone.COBALT)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name, max_length=70)
        super().save(*args, **kwargs)


class Skill(models.Model):
    """A skill that a teacher publishes and learners can request."""

    class Level(models.TextChoices):
        BEGINNER = "beginner", "Beginner friendly"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced"

    class Mode(models.TextChoices):
        ONLINE = "online", "Online"
        IN_PERSON = "in_person", "In person"
        HYBRID = "hybrid", "Hybrid"

    teacher = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="skills_taught",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="skills",
    )
    title = models.CharField(
        max_length=120,
        validators=[MinLengthValidator(5, "Give your skill a clear title (at least 5 characters).")],
    )
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(
        validators=[
            MinLengthValidator(
                40,
                "Describe what you will cover in at least 40 characters.",
            )
        ],
        help_text="What will learners walk away knowing or being able to do?",
    )
    level = models.CharField(max_length=15, choices=Level.choices, default=Level.BEGINNER)
    mode = models.CharField(max_length=12, choices=Mode.choices, default=Mode.ONLINE)
    duration_minutes = models.PositiveSmallIntegerField(
        default=60,
        validators=[
            MinValueValidator(15, "Sessions must be at least 15 minutes."),
            MaxValueValidator(480, "Keep a single session to 8 hours or less."),
        ],
        help_text="How long is one session, in minutes?",
    )
    availability = models.CharField(
        max_length=120,
        help_text="When are you usually free? e.g. Weekday evenings after 6pm.",
    )
    location = models.CharField(
        max_length=120,
        blank=True,
        help_text="Needed for in-person or hybrid sessions (e.g. Nairobi CBD or a library).",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Published",
        help_text="Unpublish to hide this skill from the public board without deleting it.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["teacher", "title"],
                name="unique_skill_title_per_teacher",
                violation_error_message=(
                    "You already have a skill with this title. Try a more specific name."
                ),
            ),
        ]
        indexes = [
            models.Index(fields=["is_active", "-created_at"], name="skill_active_created_idx"),
            models.Index(fields=["category", "is_active"], name="skill_category_active_idx"),
        ]

    def __str__(self) -> str:
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.title, max_length=130)
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        location = (self.location or "").strip()
        if self.mode in {self.Mode.IN_PERSON, self.Mode.HYBRID} and not location:
            raise ValidationError(
                {"location": "Add a meeting place for in-person or hybrid sessions."}
            )

    def get_absolute_url(self) -> str:
        return reverse("skill_detail", kwargs={"slug": self.slug})

    @property
    def duration_label(self) -> str:
        hours, minutes = divmod(self.duration_minutes, 60)
        if hours and minutes:
            return f"{hours}h {minutes}m"
        if hours:
            return f"{hours} hour{'s' if hours != 1 else ''}"
        return f"{minutes} min"

    @property
    def needs_location(self) -> bool:
        return self.mode in {self.Mode.IN_PERSON, self.Mode.HYBRID}


class Booking(models.Model):
    """A learning request from a learner to the teacher of a skill."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    ACTIVE_STATUSES = (Status.PENDING, Status.ACCEPTED)

    skill = models.ForeignKey(
        Skill,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    learner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="bookings_made",
    )
    teacher = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="bookings_received",
    )
    preferred_date = models.DateField(help_text="Pick a day that works for you.")
    preferred_time = models.TimeField(help_text="Suggest a start time.")
    message = models.TextField(
        validators=[
            MinLengthValidator(
                15,
                "Tell the teacher a little about your goal (at least 15 characters).",
            )
        ],
        help_text="Share what you already know and what you want to learn.",
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["learner", "skill"],
                condition=Q(status__in=["pending", "accepted"]),
                name="one_open_booking_per_skill",
            ),
        ]
        indexes = [
            models.Index(fields=["teacher", "status"], name="booking_teacher_status_idx"),
            models.Index(fields=["learner", "status"], name="booking_learner_status_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.learner} → {self.skill} ({self.get_status_display()})"

    def clean_fields(self, exclude=None):
        # The teacher is implied by the skill. Fill it in before field
        # validation so full_clean() works when only skill and learner are given.
        if not self.teacher_id and self.skill_id:
            self.teacher_id = self.skill.teacher_id
        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()
        errors = {}
        today = timezone.localdate()
        if self.preferred_date:
            if self.preferred_date < today:
                errors.setdefault("preferred_date", []).append(
                    "Choose today or a later date."
                )
            elif self.preferred_date > today + timedelta(days=180):
                errors.setdefault("preferred_date", []).append(
                    "Please request a date within the next 6 months."
                )

        if self.skill_id:
            if self.teacher_id is None:
                self.teacher_id = self.skill.teacher_id
            if self.learner_id and self.learner_id == self.skill.teacher_id:
                errors.setdefault("__all__", []).append(
                    "You cannot request a lesson for your own skill."
                )
            if not self.skill.is_active:
                errors.setdefault("__all__", []).append(
                    "This skill is no longer accepting requests."
                )

        if (
            self.learner_id
            and self.skill_id
            and self.status in {self.Status.PENDING, self.Status.ACCEPTED}
        ):
            duplicates = Booking.objects.filter(
                learner_id=self.learner_id,
                skill_id=self.skill_id,
                status__in=self.ACTIVE_STATUSES,
            )
            if self.pk:
                duplicates = duplicates.exclude(pk=self.pk)
            if duplicates.exists():
                errors.setdefault("__all__", []).append(
                    "You already have an open request for this skill. "
                    "Check your dashboard for its status."
                )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.skill_id and not self.teacher_id:
            self.teacher_id = self.skill.teacher_id
        super().save(*args, **kwargs)

    @property
    def is_open(self) -> bool:
        return self.status in {self.Status.PENDING, self.Status.ACCEPTED}

    @property
    def is_upcoming(self) -> bool:
        return self.status == self.Status.ACCEPTED and self.preferred_date >= timezone.localdate()
