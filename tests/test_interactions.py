"""End-to-end command, modal, and button response verification (no network)."""

from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import discord

from call_of_coding_bot.bot import CallOfCodingBot
from call_of_coding_bot.commands import CallOfCodingCog
from call_of_coding_bot.config import Settings
from call_of_coding_bot.models import Category, Nominee, VoteSession
from call_of_coding_bot.storage import SessionRepository
from call_of_coding_bot.views.panel import ControlPanel
from call_of_coding_bot.views.session import VoteView


class FakeResponse:
    def __init__(self):
        self.messages = []
        self.edits = []
        self.modals = []

    async def send_message(self, content=None, **kwargs):
        self.messages.append({"content": content, **kwargs})
        return None

    async def edit_message(self, **kwargs):
        self.edits.append(kwargs)
        return None

    async def send_modal(self, modal):
        self.modals.append(modal)
        return None


class FakeFollowup:
    def __init__(self):
        self.messages = []

    async def send(self, content=None, **kwargs):
        self.messages.append({"content": content, **kwargs})
        return None


class FakeMessage:
    def __init__(self, message_id: int, channel):
        self.id = message_id
        self.channel = channel
        self.edits = []

    async def edit(self, **kwargs):
        self.edits.append(kwargs)
        return self


class FakeChannel:
    def __init__(self, channel_id=42, members=None):
        self.id = channel_id
        self.members = members or []
        self.messages = []
        self._next_id = 1000

    async def send(self, content=None, **kwargs):
        message = FakeMessage(self._next_id, self)
        self._next_id += 1
        self.messages.append({"content": content, "kwargs": kwargs, "message": message})
        return message

    async def fetch_message(self, message_id: int):
        for entry in self.messages:
            if entry["message"].id == message_id:
                return entry["message"]
        raise discord.NotFound(SimpleNamespace(status=404, reason="Unknown Message"), "Unknown Message")


class FakeInteraction:
    def __init__(self, *, admin=False, channel=None, client=None, user_id=7):
        self.response = FakeResponse()
        self.followup = FakeFollowup()
        self.user = SimpleNamespace(
            id=user_id,
            mention=f"<@{user_id}>",
            bot=False,
            guild_permissions=SimpleNamespace(administrator=admin),
        )
        self.channel = channel or FakeChannel()
        self.channel_id = self.channel.id
        self.client = client


class FakeContext(FakeInteraction):
    async def respond(self, content=None, **kwargs):
        return await self.response.send_message(content, **kwargs)


class InteractionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = SessionRepository(Path(self._tmp.name) / "sessions.json")
        self.settings = Settings(token="fake-token", members_intent=True)
        self.bot = CallOfCodingBot(self.settings, self.repo)
        self.cog = CallOfCodingCog(self.bot, self.repo)
        self.bot.get_channel = lambda channel_id: self.channel
        self.channel = FakeChannel()
        self.admin_ctx = FakeContext(admin=True, channel=self.channel, client=self.bot)
        self.user_ctx = FakeContext(admin=False, channel=self.channel, client=self.bot)

    async def asyncTearDown(self):
        self._tmp.cleanup()

    def make_session(self, closed=False):
        session = VoteSession(
            channel_id=self.channel.id,
            title="Call of Coding — Weekly Awards",
            week_label="Week 52 • 2026",
            categories={
                Category.LIVE_CODING.value: [Nominee("n1", "Alice"), Nominee("n2", "Bob")],
                Category.VEILLE.value: [Nominee("n1", "Charlie")],
            },
            closed=closed,
        )
        self.repo.save(session)
        return session

    def button(self, view, custom_id):
        for item in view.children:
            if getattr(item, "custom_id", None) == custom_id:
                return item
        raise AssertionError(f"Button {custom_id} not found in {view.children}")

    # ---------- slash commands ----------

    async def test_call_about_is_public_with_banner(self):
        await self.cog.call_about.callback(self.cog, self.user_ctx)
        self.assertIn("About Call of Coding", self.user_ctx.response.messages[0]["content"])
        sent = self.channel.messages[0]
        embed = sent["kwargs"]["embed"]
        self.assertEqual(embed.title, "🏆 Call of Coding Bot")
        self.assertIn("attachment://call_of_coding_banner.gif", embed.image.url)
        self.assertEqual(sent["kwargs"]["file"].filename, "call_of_coding_banner.gif")
        self.assertGreaterEqual(len(embed.fields), 3)

    async def test_call_panel_admin_only_and_animated(self):
        await self.cog.call_panel.callback(self.cog, self.user_ctx)
        self.assertEqual(self.user_ctx.response.messages[0]["content"], "❌ Admins only.")
        self.assertEqual(len(self.channel.messages), 0)

        await self.cog.call_panel.callback(self.cog, self.admin_ctx)
        sent = self.channel.messages[0]
        embed = sent["kwargs"]["embed"]
        self.assertEqual(embed.title, "🗳️ Weekly Vote Panel")
        self.assertIn("attachment://call_of_coding_banner.gif", embed.image.url)
        view = sent["kwargs"]["view"]
        self.assertEqual(
            sorted(c.custom_id for c in view.children),
            ["coc:panel:create", "coc:panel:help"],
        )
        self.assertTrue(view.is_persistent())

    async def test_call_sessions_public(self):
        await self.cog.call_sessions.callback(self.cog, self.user_ctx)
        self.assertIn("No active", self.user_ctx.response.messages[0]["content"])

        session = self.make_session()
        await self.cog.call_sessions.callback(self.cog, self.user_ctx)
        text = self.user_ctx.response.messages[-1]["content"]
        self.assertIn(session.session_id, text)
        self.assertIn(session.week_label, text)

    async def test_call_results_public(self):
        await self.cog.call_results.callback(self.cog, self.user_ctx)
        self.assertIn("No matching", self.user_ctx.response.messages[-1]["content"])

        open_session = self.make_session()
        await self.cog.call_results.callback(
            self.cog, self.user_ctx, session_id=open_session.session_id
        )
        self.assertIn("still open", self.user_ctx.response.messages[-1]["content"])

        closed = self.make_session(closed=True)
        closed.votes = {"1": {Category.LIVE_CODING.value: "n1"}}
        self.repo.save(closed)
        await self.cog.call_results.callback(self.cog, self.user_ctx)
        embed = self.user_ctx.response.messages[-1]["embed"]
        self.assertIn("Closed", embed.title)
        self.assertIn("Alice", embed.fields[-1].value)

    async def test_call_close_admin_and_disables_buttons(self):
        session = self.make_session()
        message = await self.channel.send(
            embed=discord.Embed(title="vote"),
            view=VoteView(session.session_id, self.repo),
        )
        session.message_id = message.id
        self.repo.save(session)

        await self.cog.call_close.callback(self.cog, self.user_ctx, session.session_id)
        self.assertEqual(self.user_ctx.response.messages[0]["content"], "❌ Admins only.")
        self.assertFalse(self.repo.get(session.session_id).closed)

        await self.cog.call_close.callback(self.cog, self.admin_ctx, "unknown")
        self.assertIn("Unknown session", self.admin_ctx.response.messages[-1]["content"])

        await self.cog.call_close.callback(self.cog, self.admin_ctx, session.session_id)
        self.assertTrue(self.repo.get(session.session_id).closed)
        self.assertEqual(self.admin_ctx.response.messages[-1]["content"], "🔒 Vote session closed.")
        self.assertEqual(len(message.edits), 1)
        closed_view = message.edits[0]["view"]
        self.assertTrue(all(item.disabled for item in closed_view.children))

    # ---------- panel view ----------

    async def test_panel_help_and_create(self):
        panel = ControlPanel(self.repo)
        help_button = self.button(panel, "coc:panel:help")
        await help_button.callback(self.user_ctx)
        self.assertEqual(
            self.user_ctx.response.messages[0]["embed"].title, "ℹ️ How to vote"
        )

        create_button = self.button(panel, "coc:panel:create")
        await create_button.callback(self.user_ctx)
        self.assertEqual(self.user_ctx.response.messages[-1]["content"], "❌ Admins only.")

        await create_button.callback(self.admin_ctx)
        self.assertEqual(len(self.admin_ctx.response.modals), 1)

    # ---------- setup modal ----------

    async def test_modal_validation_and_creation(self):
        from call_of_coding_bot.views.panel import SessionSetupModal

        modal = SessionSetupModal(self.repo)
        modal.week_input.value = "Week 52 • 2026"
        modal.title_input.value = "Best of the week"
        modal.description_input.value = ""
        modal.live_input.value = ""
        modal.veille_input.value = "Charlie"

        await modal.callback(self.admin_ctx)
        self.assertIn("Best Live Coding", self.admin_ctx.response.messages[-1]["content"])
        self.assertEqual(len(self.repo.all()), 0)

        modal.live_input.value = "Alice, Bob"
        await modal.callback(self.admin_ctx)
        sessions = self.repo.all()
        self.assertEqual(len(sessions), 1)
        session = sessions[0]
        self.assertEqual(session.message_id, self.channel.messages[-1]["message"].id)
        self.assertIn("attachment://call_of_coding_banner.gif",
                      self.channel.messages[-1]["kwargs"]["embed"].image.url)
        self.assertIn(session.session_id, self.admin_ctx.response.messages[-1]["content"])

    # ---------- vote view ----------

    async def test_voting_changing_votes_and_closing(self):
        session = self.make_session()
        view = VoteView(session.session_id, self.repo)
        interaction = FakeInteraction(channel=self.channel, client=self.bot, user_id=7)

        await self.button(view, f"coc:vote:{session.session_id}:live_coding:n1").callback(interaction)
        await self.button(view, f"coc:vote:{session.session_id}:veille:n1").callback(interaction)
        self.assertEqual(
            self.repo.get(session.session_id).votes["7"],
            {"live_coding": "n1", "veille": "n1"},
        )
        self.assertEqual(len(interaction.followup.messages), 2)
        embed = interaction.response.edits[-1]["embed"]
        self.assertIn("**Alice** — 1 vote(s) (100%)", embed.fields[0].value)

        # Change vote: Alice loses her vote, Bob gains it.
        await self.button(view, f"coc:vote:{session.session_id}:live_coding:n2").callback(interaction)
        self.assertEqual(
            self.repo.get(session.session_id).votes["7"],
            {"live_coding": "n2", "veille": "n1"},
        )
        self.assertIn("**Bob** — 1 vote(s) (100%)", interaction.response.edits[-1]["embed"].fields[0].value)

        # Reminder: non-admin denied, admin without members_intent hinted, with intent pings non-voters.
        reminder = self.button(view, f"coc:reminder:{session.session_id}")
        non_admin = FakeInteraction(admin=False, channel=self.channel, client=self.bot, user_id=8)
        await reminder.callback(non_admin)
        self.assertEqual(non_admin.response.messages[0]["content"], "❌ Admins only.")

        self.bot.settings = Settings(token="fake-token", members_intent=False)
        admin = FakeInteraction(admin=True, channel=self.channel, client=self.bot, user_id=9)
        await reminder.callback(admin)
        self.assertIn("MEMBERS_INTENT=1", admin.response.messages[0]["content"])

        self.bot.settings = Settings(token="fake-token", members_intent=True)
        self.channel.members = [
            SimpleNamespace(id=7, mention="<@7>", bot=False),
            SimpleNamespace(id=8, mention="<@8>", bot=False),
            SimpleNamespace(id=99, mention="<@99>", bot=True),
        ]
        await reminder.callback(admin)
        self.assertIn("<@8>", self.channel.messages[-1]["content"])
        self.assertNotIn("<@7>", self.channel.messages[-1]["content"])
        self.assertNotIn("<@99>", self.channel.messages[-1]["content"])

        # Close: admin only, disables buttons, shows winners, blocks further votes.
        close_button = self.button(view, f"coc:close:{session.session_id}")
        await close_button.callback(non_admin)
        self.assertEqual(non_admin.response.messages[-1]["content"], "❌ Admins only.")

        await close_button.callback(admin)
        self.assertTrue(self.repo.get(session.session_id).closed)
        self.assertTrue(all(item.disabled for item in view.children))
        self.assertIn("Vote closed", admin.response.messages[-1]["content"])

        late = FakeInteraction(channel=self.channel, client=self.bot, user_id=8)
        await self.button(view, f"coc:vote:{session.session_id}:live_coding:n1").callback(late)
        self.assertEqual(late.response.messages[0]["content"], "❌ This vote session is closed.")
