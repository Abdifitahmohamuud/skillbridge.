"""Forms and server-side validation for SkillBridge."""

from datetime import timedelta

from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Booking, Skill, User

INPUT = {"class": "input"}


class RegisterForm(UserCreationForm):
    """Create a SkillBridge account with a name, unique email and role."""

    terms = forms.BooleanField(
        required=True,
        label="I agree to be kind, show up, and share what I learn responsibly.",
        error_messages={
            "required": "Please accept the community promise to create an account."
        },
        widget=forms.CheckboxInput(attrs={"class": "checkbox-input"}),
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "username", "email", "role")
        field_order = [
            "first_name",
            "last_name",
            "username",
            "email",
            "role",
            "password1",
            "password2",
            "terms",
        ]
        widgets = {
            "first_name": forms.TextInput(
                attrs={**INPUT, "placeholder": "Amina", "autocomplete": "given-name"}
            ),
            "last_name": forms.TextInput(
                attrs={**INPUT, "placeholder": "Okafor", "autocomplete": "family-name"}
            ),
            "username": forms.TextInput(
                attrs={
                    **INPUT,
                    "placeholder": "amina.teaches",
                    "autocomplete": "username",
                    "autocapitalize": "none",
                }
            ),
            "email": forms.EmailInput(
                attrs={**INPUT, "placeholder": "amina@example.com", "autocomplete": "email"}
            ),
            "role": forms.RadioSelect(attrs={"class": "role-options"}),
        }
        help_texts = {
            "username": "Letters, digits and @/./+/-/_ only.",
            "email": "Used to sign in and to contact you about requests.",
        }
        error_messages = {
            "username": {"unique": "That username is already taken. Try another one."},
            "email": {"unique": "An account with this email already exists. Try signing in."},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["first_name"].error_messages["required"] = "Tell us your first name."
        self.fields["last_name"].required = True
        self.fields["last_name"].error_messages["required"] = "Tell us your last name."
        self.fields["email"].required = True
        self.fields["role"].required = True
        self.fields["role"].label = "What brings you to SkillBridge?"
        self.fields["password1"].widget = forms.PasswordInput(
            attrs={
                **INPUT,
                "placeholder": "At least 8 characters",
                "autocomplete": "new-password",
                "data-password-toggle": "password1",
            }
        )
        self.fields["password2"].widget = forms.PasswordInput(
            attrs={
                **INPUT,
                "placeholder": "Type it once more",
                "autocomplete": "new-password",
                "data-password-toggle": "password2",
            }
        )
        self.fields["password1"].widget.attrs.update({"id": "id_password1"})
        self.fields["password2"].widget.attrs.update({"id": "id_password2"})
        self.fields["password1"].help_text = (
            "Use 8+ characters. Mix words, numbers and symbols so it is hard to guess."
        )
        self.fields["password2"].help_text = "Enter the same password again to confirm it."
        self.fields["terms"].label = (
            "I agree to be kind, show up, and share what I learn responsibly."
        )

    def clean_first_name(self):
        value = self.cleaned_data["first_name"].strip()
        if len(value) < 2:
            raise ValidationError("Enter at least 2 characters.")
        return value

    def clean_last_name(self):
        value = self.cleaned_data["last_name"].strip()
        if len(value) < 2:
            raise ValidationError("Enter at least 2 characters.")
        return value

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(
                "An account with this email already exists. Try signing in instead."
            )
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"].lower()
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    """Sign in with either a username or an email address."""

    username = forms.CharField(
        label="Username or email",
        widget=forms.TextInput(
            attrs={
                **INPUT,
                "placeholder": "Your username or email",
                "autocomplete": "username",
                "autofocus": True,
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                **INPUT,
                "placeholder": "Your password",
                "autocomplete": "current-password",
            }
        ),
    )
    error_messages = {
        "invalid_login": "That username/email and password do not match. Check both and try again.",
        "inactive": "This account has been deactivated. Contact the SkillBridge team for help.",
    }

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request=request, *args, **kwargs)
        self.fields["username"].widget.attrs.update({"id": "id_username"})
        self.fields["password"].widget.attrs.update({"id": "id_password"})

    def clean(self):
        identifier = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")

        if identifier and password:
            username = identifier.strip()
            if "@" in username:
                matched = User.objects.filter(email__iexact=username).first()
                if matched:
                    username = matched.get_username()
            self.user_cache = authenticate(
                self.request, username=username, password=password
            )
            if self.user_cache is None:
                raise self.get_invalid_login_error()
            self.confirm_login_allowed(self.user_cache)
        return self.cleaned_data


class SkillForm(forms.ModelForm):
    """Create or update a skill listing."""

    description = forms.CharField(
        label="What will you cover?",
        min_length=40,
        max_length=1500,
        widget=forms.Textarea(
            attrs={
                **INPUT,
                "rows": 6,
                "placeholder": (
                    "Example: We will start with three basic chords, practise one simple "
                    "song together, and finish with a short practice plan for the week."
                ),
                "data-char-count": "skill-description-count",
                "maxlength": "1500",
            }
        ),
        help_text="40–1500 characters. Be specific about what a learner will be able to do afterwards.",
        error_messages={
            "min_length": "Describe what you will cover in at least 40 characters.",
        },
    )

    class Meta:
        model = Skill
        fields = (
            "title",
            "category",
            "level",
            "mode",
            "duration_minutes",
            "availability",
            "location",
            "description",
            "is_active",
        )
        widgets = {
            "title": forms.TextInput(
                attrs={
                    **INPUT,
                    "placeholder": "e.g. Beginner acoustic guitar",
                    "maxlength": "120",
                }
            ),
            "category": forms.Select(attrs={**INPUT}),
            "level": forms.Select(attrs={**INPUT}),
            "mode": forms.Select(attrs={**INPUT, "data-mode-select": "true"}),
            "duration_minutes": forms.NumberInput(
                attrs={**INPUT, "min": "15", "max": "480", "step": "15"}
            ),
            "availability": forms.TextInput(
                attrs={
                    **INPUT,
                    "placeholder": "e.g. Weekday evenings after 6pm",
                    "maxlength": "120",
                }
            ),
            "location": forms.TextInput(
                attrs={
                    **INPUT,
                    "placeholder": "e.g. Nairobi CBD, or type “Online” for remote sessions",
                    "maxlength": "120",
                }
            ),
            "is_active": forms.CheckboxInput(attrs={"class": "switch-input"}),
        }
        labels = {
            "title": "Skill title",
            "category": "Category",
            "level": "Who is it for?",
            "mode": "How will you meet?",
            "duration_minutes": "Session length (minutes)",
            "availability": "Typical availability",
            "location": "Meeting place (for in-person or hybrid)",
            "is_active": "Publish this skill on the board",
        }
        help_texts = {
            "title": "Keep it clear and specific. 5–120 characters.",
            "duration_minutes": "Between 15 and 480 minutes. 60 minutes is a good default.",
            "availability": "Learners see this before sending a request.",
            "location": "Leave blank for online-only skills.",
            "is_active": "Unpublish any time to pause requests. You can publish it again later.",
        }
        error_messages = {
            "title": {
                "unique": "You already have a skill with this title.",
            }
        }

    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        # The teacher is assigned in the view, not chosen in the form, so the
        # form needs it to check the "one title per teacher" rule before saving.
        self.teacher = teacher or (self.instance.teacher if self.instance.teacher_id else None)
        self.fields["category"].empty_label = "Choose a category"
        self.fields["title"].widget.attrs["autofocus"] = True

    def clean_title(self):
        title = " ".join(self.cleaned_data["title"].split())
        if len(title) < 5:
            raise ValidationError("Give your skill a clear title of at least 5 characters.")
        if self.teacher is not None:
            duplicates = Skill.objects.filter(teacher=self.teacher, title__iexact=title)
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                raise ValidationError(
                    "You already have a skill with this title. Try a more specific name."
                )
        return title

    def clean_availability(self):
        availability = " ".join(self.cleaned_data["availability"].split())
        if len(availability) < 5:
            raise ValidationError("Add a little detail about when you are usually free.")
        return availability

    def clean(self):
        cleaned = super().clean()
        mode = cleaned.get("mode")
        location = (cleaned.get("location") or "").strip()
        if mode in {Skill.Mode.IN_PERSON, Skill.Mode.HYBRID} and not location:
            self.add_error(
                "location",
                "Add a meeting place for in-person or hybrid sessions.",
            )
        if mode == Skill.Mode.ONLINE:
            cleaned["location"] = ""
        elif location:
            cleaned["location"] = location
        return cleaned


class BookingForm(forms.ModelForm):
    """A learner's request for a lesson."""

    preferred_date = forms.DateField(
        label="Preferred date",
        widget=forms.DateInput(
            attrs={**INPUT, "type": "date"},
            format="%Y-%m-%d",
        ),
        input_formats=["%Y-%m-%d"],
        error_messages={
            "invalid": "Enter a valid date, for example 2026-08-24.",
            "required": "Choose a date for your lesson.",
        },
    )
    preferred_time = forms.TimeField(
        label="Preferred start time",
        widget=forms.TimeInput(
            attrs={**INPUT, "type": "time", "step": "900"},
            format="%H:%M",
        ),
        input_formats=["%H:%M", "%H:%M:%S"],
        error_messages={
            "invalid": "Enter a valid time, for example 18:30.",
            "required": "Choose a start time.",
        },
    )
    message = forms.CharField(
        label="What do you want to learn?",
        min_length=15,
        max_length=500,
        widget=forms.Textarea(
            attrs={
                **INPUT,
                "rows": 4,
                "placeholder": (
                    "Tell the teacher what you already know and what you hope to walk away with."
                ),
                "data-char-count": "booking-message-count",
                "maxlength": "500",
            }
        ),
        help_text="15–500 characters. Mention your goal so the teacher can prepare.",
        error_messages={
            "min_length": "Tell the teacher a little about your goal (at least 15 characters).",
        },
    )

    class Meta:
        model = Booking
        fields = ("preferred_date", "preferred_time", "message")

    def __init__(self, *args, skill, learner, **kwargs):
        self.skill = skill
        self.learner = learner
        kwargs.setdefault(
            "instance",
            Booking(skill=skill, learner=learner, teacher=skill.teacher),
        )
        super().__init__(*args, **kwargs)
        today = timezone.localdate()
        self.fields["preferred_date"].widget.attrs.update(
            {
                "min": today.isoformat(),
                "max": (today + timedelta(days=180)).isoformat(),
            }
        )
        if not self.is_bound and not self.initial.get("preferred_date"):
            self.initial["preferred_date"] = today + timedelta(days=1)

    def clean_preferred_date(self):
        value = self.cleaned_data["preferred_date"]
        today = timezone.localdate()
        if value < today:
            raise ValidationError("Choose today or a later date.")
        if value > today + timedelta(days=180):
            raise ValidationError("Please request a date within the next 6 months.")
        return value

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < 15:
            raise ValidationError(
                "Tell the teacher a little about your goal (at least 15 characters)."
            )
        return message

    def clean(self):
        cleaned = super().clean()
        if self.skill.teacher_id == self.learner.id:
            raise ValidationError("You cannot request a lesson for your own skill.")
        if not self.skill.is_active:
            raise ValidationError("This skill is no longer accepting requests.")
        return cleaned


class ProfileForm(forms.ModelForm):
    """Let a member update their public profile."""

    email = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(
            attrs={**INPUT, "placeholder": "you@example.com", "autocomplete": "email"}
        ),
    )
    bio = forms.CharField(
        label="About you",
        required=False,
        max_length=500,
        widget=forms.Textarea(
            attrs={
                **INPUT,
                "rows": 4,
                "placeholder": (
                    "Share what you teach, what you are learning, and how you like to swap skills."
                ),
                "maxlength": "500",
                "data-char-count": "profile-bio-count",
            }
        ),
        help_text="Optional. Up to 500 characters.",
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "role", "location", "bio")
        widgets = {
            "first_name": forms.TextInput(
                attrs={**INPUT, "placeholder": "First name", "autocomplete": "given-name"}
            ),
            "last_name": forms.TextInput(
                attrs={**INPUT, "placeholder": "Last name", "autocomplete": "family-name"}
            ),
            "role": forms.RadioSelect(attrs={"class": "role-options"}),
            "location": forms.TextInput(
                attrs={
                    **INPUT,
                    "placeholder": "City or area, e.g. Nairobi or Remote",
                    "autocomplete": "address-level2",
                    "maxlength": "100",
                }
            ),
        }
        labels = {
            "first_name": "First name",
            "last_name": "Last name",
            "email": "Email address",
            "role": "What brings you to SkillBridge?",
            "location": "Location",
            "bio": "About you",
        }
        help_texts = {
            "role": "This only shapes your dashboard. You can always teach and learn.",
            "location": "Optional. Helps learners suggest a good meeting spot.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True

    def clean_first_name(self):
        value = self.cleaned_data["first_name"].strip()
        if len(value) < 2:
            raise ValidationError("Enter at least 2 characters.")
        return value

    def clean_last_name(self):
        value = self.cleaned_data["last_name"].strip()
        if len(value) < 2:
            raise ValidationError("Enter at least 2 characters.")
        return value

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        existing = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if existing.exists():
            raise ValidationError("Another account already uses this email address.")
        return email

    def clean_bio(self):
        return (self.cleaned_data.get("bio") or "").strip()
