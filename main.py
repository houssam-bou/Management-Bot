"""Entrypoint for Call of Coding Bot."""

from __future__ import annotations

import logging

from call_of_coding_bot.bot import CallOfCodingBot
from call_of_coding_bot.config import load_settings
from call_of_coding_bot.storage import SessionRepository


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    )
    logging.getLogger("discord.utils").setLevel(logging.ERROR)
    settings = load_settings()
    repo = SessionRepository()
    bot = CallOfCodingBot(settings, repo)
    bot.run(settings.token)


if __name__ == "__main__":
    main()
