"""Input parsing and week label helpers (no Discord dependency)."""

from __future__ import annotations

from datetime import date

from call_of_coding_bot.models import MAX_NOMINEES_PER_CATEGORY, Nominee


def current_week_label(today: date | None = None) -> str:
    """Return an ISO week label such as 'Week 52 • 2026'."""
    reference = today or date.today()
    year, week, _ = reference.isocalendar()
    return f"Week {week:02d} • {year}"


def parse_nominee_names(raw: str) -> list[str]:
    """Split a comma/newline separated list into clean, unique names."""
    parts = raw.replace("\n", ",").split(",")
    seen: set[str] = set()
    names: list[str] = []

    for part in parts:
        name = " ".join(part.strip().split())
        if not name:
            continue
        key = name.casefold()
        if key in seen:
            continue
        seen.add(key)
        names.append(name)
    return names


def build_nominees(raw: str) -> list[Nominee]:
    """Create stable, short nominee IDs for button custom IDs."""
    return [
        Nominee(id=f"n{index}", name=name)
        for index, name in enumerate(parse_nominee_names(raw), start=1)
    ]


def validate_nominees(
    nominees: list[Nominee], max_count: int = MAX_NOMINEES_PER_CATEGORY
) -> str | None:
    """Return an error message if a category has too few or too many nominees."""
    if not nominees:
        return "Add at least one nominee for each category."
    if len(nominees) > max_count:
        return f"Maximum {max_count} nominees per category (got {len(nominees)})."
    return None
