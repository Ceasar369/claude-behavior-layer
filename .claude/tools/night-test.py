#!/usr/bin/env python3
"""Reason: a bug that really happened. My goodnight reached one session, and my teams waited on me all night."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import night  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import transcripts  # noqa: E402
import typist  # noqa: E402

spec = importlib.util.spec_from_file_location("reminder_night", os.path.join(os.path.dirname(HERE), "hooks", "turn-reminder.py"))
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)
SEATS = {"01": "01-advisor", "05": "05-docs-fix", "10": "10-themes-team", "20": "20-behaviour-lead",
         "31": "31-old-second-advisor"}


class Night(unittest.TestCase):
    def setUp(self):
        top = tempfile.TemporaryDirectory()
        self.addCleanup(top.cleanup)
        held = {n: {"number": n, "title": t, "session_id": f"sid-{n}", "claimed": "2026-01-01T00:00:00"}
                for n, t in SEATS.items()}
        for p in (patch.object(registry, "ROOT", top.name),
                  patch.object(registry, "WORK", os.path.join(top.name, ".claude", "state", "sessions")),
                  patch.object(hook.roads, "STATE", os.path.join(top.name, "roads")),
                  patch.object(registry, "entries", side_effect=lambda: dict(held)),
                  patch.object(registry, "claude_records", side_effect=lambda fresh=False: {
                      f"sid-{n}": {"pid": 1} for n in SEATS}),
                  patch.object(plans, "plan", side_effect=lambda nn: {"stages": [{"missions": []}]} if nn == "10" else {})):
            p.start()
            self.addCleanup(p.stop)
        for n, rec in held.items():
            registry.write_whole(os.path.join(registry.folder(n), registry.RECORD), json.dumps(rec))

    def types(self, nn: str, words: str) -> str:
        """I type WORDS into session NN: what its hook tells it."""
        out = io.StringIO()
        event = json.dumps({"prompt": words, "session_id": f"sid-{nn}"})
        with patch.object(sys, "stdin", io.StringIO(event)), contextlib.redirect_stdout(out):
            hook.main()
        return json.loads(out.getvalue())["hookSpecificOutput"]["additionalContext"]

    def passes(self, nn: str, words: str, by: str) -> str:
        """Session BY types WORDS into session NN, as panes.py say keeps it."""
        typist.note(nn, words, by)
        return self.types(nn, words)

    def test_my_night_ends_on_my_own_message_never_on_a_line_a_session_types(self):
        self.assertIn(night.TOLD, self.types("05", "Goodnight. Drive the clear rows."))
        self.assertEqual(night.goodnight()["to"], "05")
        for words, by in (("Yes, keep the theme.", "01"), ("Morning. Stop the drives.", "01"), ("Go on.", typist.TOOL),
                          ("Read your mission.", typist.LAUNCH)):
            self.passes("10", words, by)
            self.assertTrue(night.goodnight(), words)
        # Two lines typed at once reach their reader mixed, matching neither.
        typist.note("10", "Session 05: the page is in.", "05")
        typist.note("10", "Session 01: the photo is in.", "01")
        self.types("10", "Session 05: the paSession 01: the photo is in.ge is in.")
        self.assertTrue(night.goodnight())
        # A session just claimed: whose line it is, nobody kept.
        rec = {"number": "07", "title": "07-new", "claimed": time.strftime(transcripts.STAMP)}
        registry.write_whole(os.path.join(registry.folder("07"), registry.RECORD), json.dumps(rec))
        self.assertEqual(night.hear("07", "Read your brief."), "")
        self.assertTrue(night.goodnight())
        # A line read an hour and more after it was typed is still its session's.
        typist.note("10", "Keep the theme.", "01")
        self.assertEqual(night.hear("10", "Keep the theme.", time.time() + 4000), "")
        self.assertTrue(night.goodnight())
        # My night lead's command goes with my goodnight.
        self.types("20", "/night-lead")
        self.assertTrue(night.goodnight())
        # My own first message, to any session, ends it.
        self.assertIn("ended my night", self.types("20", "Morning. What is done?"))
        self.assertEqual(night.goodnight(), {})
        self.assertNotIn("night. Say", self.types("20", "Go on."))

    def test_my_message_ends_my_night_though_a_session_typed_the_same_words(self):
        self.types("05", "Goodnight.")
        self.passes("20", "Go on.", "01")
        self.assertTrue(night.goodnight())
        self.types("20", "Go on.")
        self.assertEqual(night.goodnight(), {})

    def test_my_first_message_names_each_night_report_written(self):
        for held_by, told in (("01", "`.claude/state/sessions/01/"), ("10", "`.claude/state/sessions/10/")):
            self.types("05", "Goodnight.")
            registry.write_whole(os.path.join(registry.folder(held_by), night.REPORT), "# Night report\n")
            with patch.object(night, "advisor", return_value="01" if held_by == "01" else ""):
                self.assertIn(told, self.types("05", "Morning."))

    def test_words_naming_my_sleep_that_start_no_night_say_so(self):
        self.assertIn(night.MAYBE, self.types("05", "I want to sleep soon, once I go to bed you drive."))
        self.assertEqual(night.goodnight(), {})

    def test_my_goodnight_holds_my_push_word_only_when_nothing_in_it_refuses_one(self):
        for words in ("I'm going to sleep. Drive them, and push.", "Goodnight. Push once it is green.", "Don't wait. Push it."):
            self.assertTrue(night.pushes(words), words)
        for words in ("Goodnight.", "Goodnight. No push tonight.", "Goodnight. Don't deploy or push.", "Do not ever push.",
                      "Never deploy, or push.", "Goodnight, and push.\nGoodnight. Don't push."):
            self.assertFalse(night.pushes(words), words)

    def test_a_passed_goodnight_is_told_to_my_advisor_and_my_leads_alone(self):
        self.assertNotIn("sleep", self.passes("01", "I go to sleep.", "05"))  # I never said it: no night starts.
        self.assertEqual(night.goodnight(), {})
        self.types("05", "I go to sleep.")
        self.assertEqual((night.advisor(), night.leads()), ("01", ["10", "20"]))
        for nn in ("01", "10", "20"):
            self.assertIn(night.TOLD, self.passes(nn, "I go to sleep.", "05"), nn)
        for nn in ("05", "31"):
            self.assertNotIn("sleep", self.passes(nn, "I go to sleep.", "01"), nn)

    def test_only_words_saying_i_sleep_now_are_my_goodnight(self):
        for words in ("Goodnight. Drive the clear rows.", "I am going to sleep now, at 23:26, and I expect the work to go on.",
                      "I don't care, but know that I'm going to sleep.", "ok im going to bed", "Good night everyone",
                      "That's all, I'm off to bed now", "I'll go to sleep now, you drive.",
                      "I'm going to sleep for a few hours, drive everything.", "I'm going to sleep until 8.",
                      "I'm going to sleep but keep going", "I think I'm going to sleep", "I need to go to sleep now",
                      "Tell my advisor I'm going to sleep.", "Goodnight my friend"):
            self.assertTrue(night.says(words), words)
        for words in ("I don't go to sleep yet.", "I say I go to sleep once, to any session.", "It is late, and I want to sleep soon.",
                      "When I go to sleep, my advisor drives.", "Once it is green, I go to sleep.", "Did I say goodnight?",
                      "Tell session 4 to wait, then go to sleep.", "I told you that I was going to sleep.",
                      "One goodnight of mine reaches my leads.", "goodnight(), in launch.py, hears it."):
            self.assertFalse(night.says(words), words)


if __name__ == "__main__":
    unittest.main()
