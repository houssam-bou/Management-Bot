"""Persistent vote view: one vote per category, plus admin controls."""

from __future__ import annotations

import discord
from discord import ButtonStyle, ui

from call_of_coding_bot.embeds import build_session_embed
from call_of_coding_bot.models import Category, Nominee, VoteSession
from call_of_coding_bot.services import close_session
from call_of_coding_bot.storage import SessionRepository
from call_of_coding_bot.utils import is_admin


CATEGORY_ROWS: dict[Category, int] = {
    Category.LIVE_CODING: 0,
    Category.VEILLE: 1,
}
ADMIN_ROW = 2


class NomineeButton(ui.Button):
    """A persistent button for one nominee in one category."""

    def __init__(
        self,
        session_id: str,
        category: Category,
        nominee: Nominee,
        disabled: bool,
    ) -> None:
        super().__init__(
            label=nominee.name,
            style=ButtonStyle.primary,
            custom_id=f"coc:vote:{session_id}:{category.value}:{nominee.id}",
            row=CATEGORY_ROWS[category],
            disabled=disabled,
        )
        self.session_id = session_id
        self.category = category
        self.nominee_id = nominee.id

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if isinstance(view, VoteView):
            await view.cast_vote(interaction, self.category, self.nominee_id)


class ReminderButton(ui.Button):
    def __init__(self, session_id: str, disabled: bool) -> None:
        super().__init__(
            label="🔔 Reminder",
            style=ButtonStyle.secondary,
            custom_id=f"coc:reminder:{session_id}",
            row=ADMIN_ROW,
            disabled=disabled,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if isinstance(view, VoteView):
            await view.send_reminder(interaction)


class CloseVoteButton(ui.Button):
    def __init__(self, session_id: str, disabled: bool) -> None:
        super().__init__(
            label="🔒 Close vote",
            style=ButtonStyle.danger,
            custom_id=f"coc:close:{session_id}",
            row=ADMIN_ROW,
            disabled=disabled,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if isinstance(view, VoteView):
            await view.close_vote(interaction)


class VoteView(ui.View):
    """Persistent view rebuilt from repository state on every interaction."""

    def __init__(self, session_id: str, repo: SessionRepository) -> None:
        super().__init__(timeout=None)
        self.session_id = session_id
        self.repo = repo
        self.refresh()

    def refresh(self) -> VoteSession | None:
        session = self.repo.get(self.session_id)
        if session is None:
            return None

        self.clear_items()
        for category in Category:
            for nominee in session.nominees(category):
                self.add_item(
                    NomineeButton(self.session_id, category, nominee, session.closed)
                )

        self.add_item(ReminderButton(self.session_id, session.closed))
        self.add_item(CloseVoteButton(self.session_id, session.closed))
        return session

    async def cast_vote(
        self, interaction: discord.Interaction, category: Category, nominee_id: str
    ) -> None:
        session = self.repo.get(self.session_id)
        if session is None or session.closed:
            return await interaction.response.send_message(
                "❌ This vote session is closed.", ephemeral=True
            )

        ballot = session.votes.setdefault(str(interaction.user.id), {})
        ballot[category.value] = nominee_id
        self.repo.save(session)

        self.refresh()
        await interaction.response.edit_message(
            embed=build_session_embed(session), view=self
        )
        try:
            await interaction.followup.send(
                f"✅ Your vote for **{category.label}** was recorded.", ephemeral=True
            )
        except discord.HTTPException:
            pass

    async def send_reminder(self, interaction: discord.Interaction) -> None:
        if not is_admin(interaction):
            return await interaction.response.send_message(
                "❌ Admins only.", ephemeral=True
            )

        session = self.repo.get(self.session_id)
        if session is None or session.closed:
            return await interaction.response.send_message(
                "❌ This vote session is closed.", ephemeral=True
            )

        if not getattr(interaction.client, "settings", None) or not interaction.client.settings.members_intent:
            return await interaction.response.send_message(
                "❌ Enable the Server Members Intent in the Developer Portal and set "
                "`MEMBERS_INTENT=1` in .env to use reminders.",
                ephemeral=True,
            )

        channel = interaction.channel
        members = [
            member
            for member in getattr(channel, "members", [])
            if not member.bot
            and not all(
                session.has_voted_in(str(member.id), category) for category in Category
            )
        ]

        if not members:
            return await interaction.response.send_message(
                "✅ Everyone already voted.", ephemeral=True
            )

        await channel.send(
            "🔔 **Call of Coding is open!** Vote for 💻 Best Live Coding and "
            "🔍 Best Veille of the Week using the buttons above.\n\n"
            + " ".join(member.mention for member in members)
        )
        await interaction.response.send_message("🔔 Reminder sent.", ephemeral=True)

    async def close_vote(self, interaction: discord.Interaction) -> None:
        if not is_admin(interaction):
            return await interaction.response.send_message(
                "❌ Admins only.", ephemeral=True
            )

        session = self.repo.get(self.session_id)
        if session is None or session.closed:
            return await interaction.response.send_message(
                "❌ This vote session is already closed.", ephemeral=True
            )

        await close_session(interaction.client, self.repo, session)
        self.refresh()
        await interaction.response.send_message(
            "🔒 Vote closed. Winners are displayed in the session embed.",
            ephemeral=True,
        )
