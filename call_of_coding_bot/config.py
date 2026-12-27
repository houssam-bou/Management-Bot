"""Application configuration loaded from the environment."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    token: str
    guild_id: int | None = None
    members_intent: bool = False


def load_settings() -> Settings:
    """Read required settings, failing early with a clear message."""
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise RuntimeError(
            "DISCORD_TOKEN is missing. Copy .env.example to .env and set DISCORD_TOKEN."
        )

    guild_id_raw = os.getenv("GUILD_ID")
    guild_id = int(guild_id_raw) if guild_id_raw else None
    members_intent = os.getenv("MEMBERS_INTENT", "0").strip() == "1"
    return Settings(token=token, guild_id=guild_id, members_intent=members_intent)
