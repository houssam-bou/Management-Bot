"""Bot definition, presence animation, and lifecycle."""

from __future__ import annotations

import logging

import discord
from discord.ext import tasks

from call_of_coding_bot.commands import CallOfCodingCog
from call_of_coding_bot.config import Settings
from call_of_coding_bot.storage import SessionRepository
from call_of_coding_bot.views.panel import ControlPanel
from call_of_coding_bot.views.session import VoteView


log = logging.getLogger(__name__)

PRESENCE_MESSAGES = (
    "💻 Best Live Coding • 🔍 Best Veille of the Week",
    "🗳️ /call_panel to launch the weekly vote",
    "🏆 Community awards are open",
    "ℹ️ /call_about for how voting works",
)


class CallOfCodingBot(discord.Bot):
    """Weekly vote bot for Best Live Coding and Best Veille of the Week."""

    def __init__(self, settings: Settings, repo: SessionRepository) -> None:
        intents = discord.Intents.default()
        intents.members = settings.members_intent

        super().__init__(
            intents=intents,
            description=(
                "Call of Coding Bot — vote for the best live coding "
                "and best veille of the week."
            ),
            debug_guilds=[settings.guild_id] if settings.guild_id else None,
        )
        self.settings = settings
        self.repo = repo
        self.add_cog(CallOfCodingCog(self, repo))
        self._presence_index = 0

    @tasks.loop(seconds=30)
    async def animate_presence(self) -> None:
        """Cycle the bot's status so it feels alive in the member list."""
        message = PRESENCE_MESSAGES[self._presence_index % len(PRESENCE_MESSAGES)]
        self._presence_index += 1
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching, name=message
            )
        )

    async def on_ready(self) -> None:
        """Register persistent views (requires a running event loop) on connect."""
        self.add_view(ControlPanel(self.repo))
        for session in self.repo.active():
            self.add_view(VoteView(session.session_id, self.repo))
        if not self.animate_presence.is_running():
            self.animate_presence.start()
        log.info("Logged in as %s — Call of Coding Bot", self.user)

    async def close(self) -> None:
        self.animate_presence.cancel()
        await super().close()
