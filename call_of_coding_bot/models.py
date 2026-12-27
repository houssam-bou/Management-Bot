"""Domain model for Call of Coding vote sessions."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


MAX_NOMINEES_PER_CATEGORY = 5


class Category(str, Enum):
    """The two weekly awards voted on by the community."""

    LIVE_CODING = "live_coding"
    VEILLE = "veille"

    @property
    def label(self) -> str:
        return "Best Live Coding" if self is Category.LIVE_CODING else "Best Veille"

    @property
    def emoji(self) -> str:
        return "💻" if self is Category.LIVE_CODING else "🔍"

    @property
    def title(self) -> str:
        return f"{self.emoji} {self.label}"


@dataclass
class Nominee:
    id: str
    name: str

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name}

    @classmethod
    def from_dict(cls, data: dict) -> Nominee:
        return cls(id=str(data["id"]), name=str(data["name"]))


@dataclass
class VoteSession:
    channel_id: int
    title: str
    week_label: str
    categories: dict[str, list[Nominee]]
    description: str = ""
    votes: dict[str, dict[str, str]] = field(default_factory=dict)
    session_id: str = field(default_factory=lambda: uuid4().hex[:12])
    message_id: int | None = None
    closed: bool = False
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def nominees(self, category: Category) -> list[Nominee]:
        return self.categories.get(category.value, [])

    def tally(self, category: Category) -> dict[str, int]:
        counts = {nominee.id: 0 for nominee in self.nominees(category)}
        for ballot in self.votes.values():
            choice = ballot.get(category.value)
            if choice in counts:
                counts[choice] += 1
        return counts

    def winners(self, category: Category) -> list[Nominee]:
        """Return all nominees tied for the most votes (empty if no votes)."""
        counts = self.tally(category)
        best = max(counts.values(), default=0)
        if best == 0:
            return []
        return [n for n in self.nominees(category) if counts[n.id] == best]

    @property
    def voters_count(self) -> int:
        return sum(1 for ballot in self.votes.values() if ballot)

    def has_voted_in(self, user_id: str, category: Category) -> bool:
        return category.value in self.votes.get(user_id, {})

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "channel_id": self.channel_id,
            "message_id": self.message_id,
            "title": self.title,
            "week_label": self.week_label,
            "description": self.description,
            "categories": {
                key: [nominee.to_dict() for nominee in nominees]
                for key, nominees in self.categories.items()
            },
            "votes": self.votes,
            "closed": self.closed,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> VoteSession:
        return cls(
            session_id=str(data["session_id"]),
            channel_id=int(data["channel_id"]),
            message_id=int(data["message_id"]) if data.get("message_id") else None,
            title=str(data["title"]),
            week_label=str(data["week_label"]),
            description=str(data.get("description", "")),
            categories={
                key: [Nominee.from_dict(item) for item in nominees]
                for key, nominees in data["categories"].items()
            },
            votes=data.get("votes", {}),
            closed=bool(data.get("closed", False)),
            created_at=str(data.get("created_at", "")),
        )
