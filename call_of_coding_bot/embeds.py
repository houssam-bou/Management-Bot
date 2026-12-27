"""Embed builders for the panel, vote sessions, and public info commands."""

from __future__ import annotations

from discord import Embed

from call_of_coding_bot.branding import (
    COLOR_ABOUT,
    COLOR_CLOSED,
    COLOR_OPEN,
    COLOR_PANEL,
    brand,
)
from call_of_coding_bot.models import Category, VoteSession


def build_panel_embed() -> Embed:
    embed = Embed(
        title="🗳️ Weekly Vote Panel",
        description=(
            "Welcome to **Call of Coding** — the community vote for the best of the week!\n\n"
            "**1.** An admin clicks **📝 Create weekly vote** and adds the nominees.\n"
            "**2.** Everyone votes once per category by clicking a nominee button.\n"
            "**3.** Results update live; an admin closes the vote to crown the winners."
        ),
        color=COLOR_PANEL,
    )
    embed.add_field(
        name="💻 Best Live Coding",
        value="Vote for the most inspiring live coding session of the week.",
        inline=True,
    )
    embed.add_field(
        name="🔍 Best Veille of the Week",
        value="Vote for the sharpest tech watch / veille share of the week.",
        inline=True,
    )
    return brand(embed)


def format_category_results(session: VoteSession, category: Category) -> str:
    counts = session.tally(category)
    total = sum(counts.values())
    winner_ids = {winner.id for winner in session.winners(category)}
    lines: list[str] = []

    for nominee in session.nominees(category):
        votes = counts[nominee.id]
        percent = round(votes / total * 100) if total else 0
        bar = "█" * (percent // 10) + "░" * (10 - percent // 10)
        crown = " 👑" if session.closed and nominee.id in winner_ids else ""
        lines.append(f"`{bar}` **{nominee.name}**{crown} — {votes} vote(s) ({percent}%)")

    return "\n".join(lines)


def build_session_embed(session: VoteSession) -> Embed:
    status = "🔒 Closed" if session.closed else "🗳️ Open"
    title = f"{session.week_label} — {status}"
    description = session.title or "Call of Coding — Weekly Awards"

    if session.description:
        description += f"\n\n{session.description}"
    if not session.closed:
        description += (
            "\n\nClick one nominee per category below. You can change your vote "
            "until the vote closes."
        )

    embed = Embed(
        title=title,
        description=description,
        color=COLOR_CLOSED if session.closed else COLOR_OPEN,
    )

    for category in Category:
        embed.add_field(
            name=category.title,
            value=format_category_results(session, category),
            inline=False,
        )

    if session.closed:
        winners_line = " • ".join(
            f"{category.emoji} **{', '.join(w.name for w in session.winners(category)) or 'No votes'}"
            for category in Category
        )
        embed.add_field(name="🏆 Winners", value=winners_line, inline=False)
        footer = "Voting closed — results are final."
    else:
        footer = "One vote per category • Admins can remind or close the vote."

    embed.set_footer(text=f"Call of Coding • {footer} • {session.voters_count} voter(s)")
    return brand(embed)


def build_about_embed() -> Embed:
    embed = Embed(
        title="🏆 Call of Coding Bot",
        description=(
            "The weekly community vote for **💻 Best Live Coding** and "
            "**🔍 Best Veille of the Week**.\n"
            "Anyone can vote — no account or registration needed."
        ),
        color=COLOR_ABOUT,
    )
    embed.add_field(
        name="🗳️ Public commands",
        value=(
            "`/call_about` — about the bot and how voting works\n"
            "`/call_sessions` — list open vote sessions\n"
            "`/call_results` — latest winners (or pass a session ID)"
        ),
        inline=False,
    )
    embed.add_field(
        name="🛠️ Admin commands",
        value=(
            "`/call_panel` — post the animated voting panel\n"
            "`/call_close <session_id>` — close a vote session remotely"
        ),
        inline=False,
    )
    embed.add_field(
        name="✨ How a vote works",
        value=(
            "An admin creates a session with nominees for both categories. "
            "Click one button per category to vote, change your pick anytime, "
            "and watch the live results. When voting closes, the winners are crowned 👑."
        ),
        inline=False,
    )
    return brand(embed)


def build_howto_embed() -> Embed:
    embed = Embed(
        title="ℹ️ How to vote",
        description=(
            "1. Find the active **Call of Coding** vote message in the channel.\n"
            "2. Row 1: pick your **💻 Best Live Coding** nominee.\n"
            "3. Row 2: pick your **🔍 Best Veille of the Week** nominee.\n"
            "4. Change your mind? Click another nominee — your vote is updated.\n"
            "5. When an admin closes the vote, the winners appear with 👑."
        ),
        color=COLOR_ABOUT,
    )
    return brand(embed)
