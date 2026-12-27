"""Slash commands for Call of Coding Bot."""

from __future__ import annotations

import discord
from discord import Cog
from discord.commands import slash_command

from call_of_coding_bot.branding import send_with_banner
from call_of_coding_bot.embeds import build_about_embed, build_panel_embed, build_session_embed
from call_of_coding_bot.services import close_session
from call_of_coding_bot.storage import SessionRepository
from call_of_coding_bot.views.panel import ControlPanel


class CallOfCodingCog(Cog):
    def __init__(self, bot: discord.Bot, repo: SessionRepository) -> None:
        self.bot = bot
        self.repo = repo

    @slash_command(
        name="call_about", description="About Call of Coding Bot and how voting works."
    )
    async def call_about(self, ctx: discord.ApplicationContext) -> None:
        await ctx.respond("ℹ️ About Call of Coding Bot", ephemeral=True)
        await send_with_banner(ctx.channel, build_about_embed())

    @slash_command(name="call_panel", description="Send the Call of Coding vote panel.")
    async def call_panel(self, ctx: discord.ApplicationContext) -> None:
        if not ctx.user.guild_permissions.administrator:
            return await ctx.respond("❌ Admins only.", ephemeral=True)

        await ctx.respond("✅ Call of Coding panel sent.", ephemeral=True)
        await send_with_banner(
            ctx.channel, build_panel_embed(), view=ControlPanel(self.repo)
        )

    @slash_command(name="call_sessions", description="List active vote sessions.")
    async def call_sessions(self, ctx: discord.ApplicationContext) -> None:
        active = self.repo.active()
        if not active:
            return await ctx.respond("🗳️ No active vote sessions right now.", ephemeral=True)

        lines = [
            f"`{s.session_id}` • {s.week_label} • <#{s.channel_id}>"
            for s in active
        ]
        await ctx.respond(
            "🗳️ **Active vote sessions**\n" + "\n".join(lines), ephemeral=True
        )

    @slash_command(
        name="call_results", description="Show the latest winners (or a session by ID)."
    )
    async def call_results(
        self,
        ctx: discord.ApplicationContext,
        session_id: str | None = None,
    ) -> None:
        if session_id:
            session = self.repo.get(session_id.strip())
        else:
            closed = [s for s in self.repo.all() if s.closed]
            session = closed[0] if closed else None

        if session is None:
            return await ctx.respond("❌ No matching vote session found.", ephemeral=True)
        if not session.closed:
            return await ctx.respond(
                "⏳ This vote session is still open — results appear once it closes.",
                ephemeral=True,
            )

        await ctx.respond(embed=build_session_embed(session), ephemeral=True)

    @slash_command(name="call_close", description="Close a vote session by its ID.")
    async def call_close(
        self, ctx: discord.ApplicationContext, session_id: str
    ) -> None:
        if not ctx.user.guild_permissions.administrator:
            return await ctx.respond("❌ Admins only.", ephemeral=True)

        session = self.repo.get(session_id.strip())
        if session is None:
            return await ctx.respond("❌ Unknown session ID.", ephemeral=True)
        if session.closed:
            return await ctx.respond("❌ This session is already closed.", ephemeral=True)

        await close_session(self.bot, self.repo, session)
        await ctx.respond("🔒 Vote session closed.", ephemeral=True)
