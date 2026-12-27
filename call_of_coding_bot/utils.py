"""Small shared helpers."""

from __future__ import annotations

import discord


def is_admin(interaction: discord.Interaction) -> bool:
    """Check administrator permission on the current guild."""
    permissions = getattr(interaction.user, "guild_permissions", None)
    return bool(permissions and permissions.administrator)
