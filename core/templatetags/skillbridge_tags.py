"""Reusable template helpers for SkillBridge."""

import re

from django import template
from django.utils.html import format_html

register = template.Library()

_SAFE_NAME = re.compile(r"^[a-z0-9-]+$")


@register.simple_tag
def icon(name: str, css_class: str = "icon"):
    """Render an SVG symbol from the sprite in base.html."""
    if not _SAFE_NAME.match(name or ""):
        return ""
    return format_html(
        '<svg class="{}" aria-hidden="true" focusable="false"><use href="#icon-{}"></use></svg>',
        css_class,
        name,
    )


@register.filter
def add_query(url: str, query: str) -> str:
    """Append a query string to a URL using '?' or '&' as appropriate."""
    if not query:
        return url
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}{query}"
