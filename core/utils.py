"""Small shared helpers for SkillBridge."""

from django.utils.text import slugify


def unique_slugify(instance, value: str, slug_field: str = "slug", max_length: int = 130) -> str:
    """Return a URL-safe slug that is unique for the instance's model."""
    base = slugify(value)[:max_length].strip("-") or "item"
    model = instance.__class__
    candidate = base
    counter = 2

    while (
        model._default_manager.filter(**{slug_field: candidate})
        .exclude(pk=instance.pk)
        .exists()
    ):
        suffix = f"-{counter}"
        candidate = f"{base[: max_length - len(suffix)]}{suffix}"
        counter += 1
    return candidate
