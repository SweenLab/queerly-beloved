"""Stable module identifiers shared by planning APIs."""
MODULES = (
    "tasks", "calendar", "budget", "guests", "invitations", "party", "seating",
    "events", "venues", "vendors", "documents", "notes", "design", "ceremony",
    "reception", "attire", "food", "music", "photography", "transport",
    "accommodations", "timeline", "honeymoon", "gifts", "reports", "wrapup",
)
RECORD_MODULES = set(MODULES) - {"tasks", "calendar", "events", "guests", "party", "reports"}

def default_layout():
    return [{"id": x, "wide": x in ("tasks", "upcoming")} for x in
            ("tasks", "countdown", "budget", "rsvps", "upcoming")]

WIDGETS = ("tasks", "countdown", "budget", "rsvps", "upcoming", "payments",
           "vendors", "seating", "party", "palette", "documents", "notes",
           "design", "timeline", "gifts", "activity", "quick")
