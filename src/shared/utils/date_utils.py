from datetime import UTC, datetime

UNITS = (("week", 7 * 24 * 3600), ("day", 24 * 3600), ("hour", 3600), ("minute", 60))


def time_ago(date: datetime | None) -> str:
    """How long ago it was: "2 days ago". The date needs a time zone. "—" if there is none."""
    if date is None:
        return "—"

    seconds = (datetime.now(UTC) - date).total_seconds()
    for unit, unit_seconds in UNITS:
        amount = int(seconds // unit_seconds)
        if amount >= 1:
            return f"{amount} {unit}{'' if amount == 1 else 's'} ago"
    return "just now"
