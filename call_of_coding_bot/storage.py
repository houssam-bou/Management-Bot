"""JSON-backed persistence for vote sessions so buttons survive restarts."""

from __future__ import annotations

import json
import os
from pathlib import Path

from call_of_coding_bot.models import VoteSession


class SessionRepository:
    def __init__(self, path: Path | str = Path("data/sessions.json")):
        self.path = Path(path)
        self._sessions: dict[str, VoteSession] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Could not load sessions from {self.path}: {exc}") from exc

        for raw in data.get("sessions", []):
            try:
                session = VoteSession.from_dict(raw)
            except (KeyError, TypeError, ValueError):
                continue
            self._sessions[session.session_id] = session

    def _flush(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"sessions": [s.to_dict() for s in self._sessions.values()]}
        temp_path = self.path.with_suffix(".tmp")
        temp_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        os.replace(temp_path, self.path)

    def get(self, session_id: str) -> VoteSession | None:
        return self._sessions.get(session_id)

    def all(self) -> list[VoteSession]:
        return sorted(self._sessions.values(), key=lambda s: s.created_at, reverse=True)

    def active(self) -> list[VoteSession]:
        return [s for s in self.all() if not s.closed]

    def save(self, session: VoteSession) -> None:
        self._sessions[session.session_id] = session
        self._flush()

    def close(self, session_id: str) -> VoteSession | None:
        session = self.get(session_id)
        if session is None:
            return None
        session.closed = True
        self.save(session)
        return session
