"""Template context shared across every page."""

from .models import Booking


def dashboard_badges(request):
    """Add the number of pending requests awaiting the signed-in teacher."""
    pending_count = 0
    if request.user.is_authenticated:
        pending_count = Booking.objects.filter(
            teacher=request.user,
            status=Booking.Status.PENDING,
        ).count()
    return {"pending_requests_count": pending_count}
