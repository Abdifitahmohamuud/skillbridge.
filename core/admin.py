"""Django admin configuration for SkillBridge."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import AdminUserCreationForm
from django.db.models import Count

from .models import Booking, Category, Skill, User

admin.site.site_header = "SkillBridge administration"
admin.site.site_title = "SkillBridge admin"
admin.site.index_title = "Manage the SkillBridge community"


class SkillBridgeUserCreationForm(AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = ("username", "email", "first_name", "last_name", "role")


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form = SkillBridgeUserCreationForm
    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "role",
        "is_active",
        "is_staff",
        "date_joined",
    )
    list_filter = ("role", "is_active", "is_staff", "is_superuser")
    search_fields = ("username", "first_name", "last_name", "email")
    ordering = ("username",)
    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "SkillBridge profile",
            {"fields": ("role", "location", "bio")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("username", "usable_password", "password1", "password2"),
            },
        ),
        (
            "Profile",
            {
                "classes": ("wide",),
                "fields": ("email", "first_name", "last_name", "role", "location"),
            },
        ),
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon", "tone", "skill_count")
    list_filter = ("tone",)
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}
    fields = ("name", "slug", "description", "icon", "tone")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_skill_count=Count("skills"))

    @admin.display(description="Skills", ordering="_skill_count")
    def skill_count(self, obj):
        return obj._skill_count


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "teacher",
        "category",
        "level",
        "mode",
        "duration_minutes",
        "is_active",
        "created_at",
    )
    list_filter = ("is_active", "category", "level", "mode")
    search_fields = ("title", "description", "teacher__username", "teacher__email")
    list_select_related = ("teacher", "category")
    readonly_fields = ("slug", "created_at", "updated_at")
    date_hierarchy = "created_at"
    actions = ("publish_skills", "pause_skills")
    fieldsets = (
        (
            "The skill",
            {"fields": ("title", "slug", "category", "description")},
        ),
        (
            "Session details",
            {
                "fields": (
                    "teacher",
                    "level",
                    "mode",
                    "duration_minutes",
                    "availability",
                    "location",
                )
            },
        ),
        ("Visibility", {"fields": ("is_active", "created_at", "updated_at")}),
    )

    @admin.action(description="Publish selected skills")
    def publish_skills(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} skill(s) published.")

    @admin.action(description="Pause selected skills")
    def pause_skills(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} skill(s) paused.")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "skill",
        "learner",
        "teacher",
        "preferred_date",
        "preferred_time",
        "status",
        "created_at",
    )
    list_filter = ("status", "preferred_date", "created_at")
    search_fields = (
        "skill__title",
        "learner__username",
        "learner__email",
        "teacher__username",
        "teacher__email",
    )
    list_select_related = ("skill", "learner", "teacher")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "preferred_date"
    fields = (
        "skill",
        "teacher",
        "learner",
        "preferred_date",
        "preferred_time",
        "message",
        "status",
        "created_at",
        "updated_at",
    )
