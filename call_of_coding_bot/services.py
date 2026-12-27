"""Shared application actions used by both views and slash commands."""

from __future__ import annotations

import discord

from call_of_coding_bot.embeds import build_session_embed
from call_of_coding_bot.models import VoteSession
from call_of_coding_bot.storage import SessionRepository


async def close_session(
    bot: discord.Bot, repo: SessionRepository, session: VoteSession
) -> VoteSession:
    """Mark the session closed and disable its buttons on the original message."""
    from call_of_coding_bot.views.session import VoteView

    session = repo.close(session.session_id) or session
    view = VoteView(session.session_id, repo)
    embed = build_session_embed(session)

    channel = bot.get_channel(session.channel_id)
    if channel is not None and session.message_id is not None:
        try:
            message = await channel.fetch_message(session.message_id)
        except discord.NotFound:
            pass
        else:
            await message.edit(embed=embed, view=view)

    return session
