"""Visual branding shared by all Call of Coding messages."""

from __future__ import annotations

from pathlib import Path

import discord


BOT_NAME = "Call of Coding Bot"
BRAND = "🏆 CALL OF CODING"
BANNER_FILENAME = "call_of_coding_banner.gif"
BANNER_PATH = Path(__file__).resolve().parent.parent / "assets" / BANNER_FILENAME

COLOR_PANEL = 0x3498DB
COLOR_OPEN = 0x2ECC71
COLOR_CLOSED = 0xF1C40F
COLOR_ABOUT = 0x5865F2
FOOTER = "Call of Coding • Weekly Community Awards"


def banner_file() -> discord.File | None:
    """Return the animated banner as a Discord attachment, if the asset exists."""
    if not BANNER_PATH.exists():
        return None
    return discord.File(str(BANNER_PATH), filename=BANNER_FILENAME)


def attach_banner(embed: discord.Embed) -> discord.Embed | None:
    """Attach the animated banner to an embed (kept separate so callers can send the File)."""
    if not BANNER_PATH.exists():
        return None
    embed.set_image(url=f"attachment://{BANNER_FILENAME}")
    return embed


def brand(embed: discord.Embed) -> discord.Embed:
    embed.set_author(name=BRAND)
    if embed.footer is None or not embed.footer.text:
        embed.set_footer(text=FOOTER)
    return embed


async def send_with_banner(target, embed: discord.Embed, **kwargs):
    """Send an embed with the animated GIF banner attached, if available."""
    banner = banner_file()
    if banner is not None:
        embed.set_image(url=f"attachment://{BANNER_FILENAME}")
        kwargs["file"] = banner
    return await target.send(embed=embed, **kwargs)
