"""Unit tests for the Discord-independent domain logic."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from call_of_coding_bot.models import Category, Nominee, VoteSession
from call_of_coding_bot.parsing import (
    build_nominees,
    current_week_label,
    parse_nominee_names,
    validate_nominees,
)
from call_of_coding_bot.storage import SessionRepository


class ParsingTests(unittest.TestCase):
    def test_parse_nominee_names_dedupes_and_trims(self):
        self.assertEqual(
            parse_nominee_names(" Alice , bob\nALICE,  , Charlie "),
            ["Alice", "bob", "Charlie"],
        )

    def test_build_nominees_produces_stable_ids(self):
        self.assertEqual(
            [(n.id, n.name) for n in build_nominees("Alice, Bob")],
            [("n1", "Alice"), ("n2", "Bob")],
        )

    def test_validation(self):
        self.assertIsNotNone(validate_nominees([]))
        self.assertIsNone(validate_nominees(build_nominees("A, B")))
        self.assertIsNotNone(validate_nominees(build_nominees("A,B,C,D,E,F")))

    def test_week_label(self):
        self.assertEqual(current_week_label(date(2026, 12, 27)), "Week 52 • 2026")


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.session = VoteSession(
            channel_id=123,
            title="Weekly Awards",
            week_label="Week 52 • 2026",
            categories={
                Category.LIVE_CODING.value: [Nominee("n1", "Alice"), Nominee("n2", "Bob")],
                Category.VEILLE.value: [Nominee("n1", "Charlie")],
            },
        )

    def test_tally_and_winners(self):
        self.session.votes = {
            "1": {Category.LIVE_CODING.value: "n1", Category.VEILLE.value: "n1"},
            "2": {Category.LIVE_CODING.value: "n1"},
            "3": {Category.LIVE_CODING.value: "n2"},
        }
        self.assertEqual(self.session.tally(Category.LIVE_CODING), {"n1": 2, "n2": 1})
        self.assertEqual([n.name for n in self.session.winners(Category.LIVE_CODING)], ["Alice"])
        self.assertEqual(self.session.voters_count, 3)

    def test_tie_returns_both_winners(self):
        self.session.votes = {
            "1": {Category.LIVE_CODING.value: "n1"},
            "2": {Category.LIVE_CODING.value: "n2"},
        }
        self.assertEqual(
            {n.name for n in self.session.winners(Category.LIVE_CODING)},
            {"Alice", "Bob"},
        )

    def test_repository_roundtrip_and_close(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = SessionRepository(Path(tmp) / "sessions.json")
            repo.save(self.session)

            reloaded = SessionRepository(Path(tmp) / "sessions.json")
            fetched = reloaded.get(self.session.session_id)
            self.assertIsNotNone(fetched)
            assert fetched is not None
            self.assertEqual(fetched.categories, self.session.categories)
            self.assertEqual(len(reloaded.active()), 1)

            reloaded.close(fetched.session_id)
            self.assertEqual(len(reloaded.active()), 0)
            self.assertTrue(reloaded.get(fetched.session_id).closed)  # type: ignore[union-attr]


if __name__ == "__main__":
    unittest.main()
