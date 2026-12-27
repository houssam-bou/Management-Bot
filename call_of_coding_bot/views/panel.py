"""Admin panel and modal used to create a weekly vote session."""

from __future__ import annotations

import discord
from discord import ButtonStyle, ui

from call_of_coding_bot.branding import send_with_banner
from call_of_coding_bot.embeds import build_howto_embed, build_session_embed
from call_of_coding_bot.models import Category, VoteSession
from call_of_coding_bot.parsing import (
    build_nominees,
    current_week_label,
    validate_nominees,
)
from call_of_coding_bot.storage import SessionRepository
from call_of_coding_bot.utils import is_admin
from call_of_coding_bot.views.session import VoteView


class SessionSetupModal(ui.Modal):
    """Collect the week label and nominees for both awards."""

    def __init__(self, repo: SessionRepository) -> None:
        super().__init__(title="Call of Coding — New vote session")
        self.repo = repo

        self.week_input = ui.InputText(
            label="Week label",
            custom_id="coc:setup:week",
            value=current_week_label(),
            placeholder="Week 52 • 2026",
            max_length=60,
        )
        self.title_input = ui.InputText(
            label="Session title",
            custom_id="coc:setup:title",
            placeholder="Best of the week",
            required=False,
            max_length=100,
        )
        self.description_input = ui.InputText(
            label="Description (optional)",
            custom_id="coc:setup:description",
            placeholder="Vote for the standout live coding and veille of the week.",
            required=False,
            max_length=300,
        )
        self.live_input = ui.InputText(
            label="💻 Best Live Coding nominees",
            custom_id="coc:setup:live",
            placeholder="Alice, Bob, Charlie",
            max_length=300,
        )
        self.veille_input = ui.InputText(
            label="🔍 Best Veille nominees",
            custom_id="coc:setup:veille",
            placeholder="Dave, Emma, Frank",
            max_length=300,
        )

        for field in (
            self.week_input,
            self.title_input,
            self.description_input,
            self.live_input,
            self.veille_input,
        ):
            self.add_item(field)

    async def callback(self, interaction: discord.Interaction) -> None:
        nominees = {
            Category.LIVE_CODING: build_nominees(self.live_input.value or ""),
            Category.VEILLE: build_nominees(self.veille_input.value or ""),
        }

        for category, items in nominees.items():
            error = validate_nominees(items)
            if error:
                return await interaction.response.send_message(
                    f"❌ **{category.label}**: {error}", ephemeral=True
                )

        session = VoteSession(
            channel_id=interaction.channel_id,
            week_label=(self.week_input.value or current_week_label()).strip(),
            title=(self.title_input.value or "Call of Coding — Weekly Awards").strip(),
            description=(self.description_input.value or "").strip(),
            categories={key: items for key, items in nominees.items()},
        )
        self.repo.save(session)

        message = await send_with_banner(
            interaction.channel,
            build_session_embed(session),
            view=VoteView(session.session_id, self.repo),
        )
        session.message_id = message.id
        self.repo.save(session)

        await interaction.response.send_message(
            f"✅ Vote session `{session.session_id}` created.", ephemeral=True
        )


class HelpButton(ui.Button):
    def __init__(self) -> None:
        super().__init__(
            label="ℹ️ How it works",
            style=ButtonStyle.secondary,
            custom_id="coc:panel:help",
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            embed=build_howto_embed(), ephemeral=True
        )


class ControlPanel(ui.View):
    """Persistent panel sent by /call_panel: public help + admin creation."""

    def __init__(self, repo: SessionRepository) -> None:
        super().__init__(timeout=None)
        self.repo = repo
        self.add_item(HelpButton())

    @ui.button(
        label="📝 Create weekly vote",
        style=ButtonStyle.primary,
        custom_id="coc:panel:create",
    )
    async def create(
        self, button: ui.Button, interaction: discord.Interaction
    ) -> None:
        if not is_admin(interaction):
            return await interaction.response.send_message(
                "❌ Admins only.", ephemeral=True
            )
        await interaction.response.send_modal(SessionSetupModal(self.repo))
