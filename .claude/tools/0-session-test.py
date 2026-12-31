#!/usr/bin/env python3
"""Reason: data loss. Check a seat's claim never deletes the work its folder holds."""

import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(CLAUDE, "lib"))
import drive  # noqa: E402,F401  loaded before the test moves ROOT: a free number's pick loads it, and it reads pages
import hook  # noqa: E402
import registry  # noqa: E402
import ties  # noqa: E402


def load(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), os.path.join(CLAUDE, "hooks", f"{name}.py"))
    found = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(found)
    return found


start = load("0-session")


class Done(Exception):
    pass


class Words(list):
    def first(self) -> str:
        return self[0] if self else ""


def said(event: dict, *words: str) -> Words:
    got = Words(words)
    got.event = event
    return got


class SeatWork(unittest.TestCase):
    """A sessions folder of its own: seat 01's old session no longer runs, its folder holding its work."""

    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top)
        self.work = os.path.join(self.top, "sessions")
        for name, value in (("WORK", self.work), ("ROOT", self.top)):
            p = mock.patch.object(registry, name, value, create=True)
            p.start()
            self.addCleanup(p.stop)
        quiet = [
            (registry, "claude_records", lambda *a, **k: {}),
            (start.panes, "say", lambda *a, **k: True),
            (start.panes, "me", lambda: ""),
            (start.plans, "claim", lambda *a, **k: None),
            (start.serve, "forget", lambda *a, **k: None),
        ]
        for target, name, value in quiet:
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.seat("01", "old-advisor-session", "01-advisor")
        for name, text in (("report.md", "My report.\n"), ("teams.json", "{}\n"),
                           ("waves/wave-1.md", "# Wave 1\n"), ("waves/wave-7.md", "# Wave 7\n"),
                           ("handovers/1.md", "# 01-advisor\n"), ("transcript-01.md", "turns\n")):
            self.write("01", name, text)

    def seat(self, number: str, session_id: str, title: str, **more) -> None:
        os.makedirs(registry.folder(number), exist_ok=True)
        with open(os.path.join(registry.folder(number), registry.RECORD), "w") as f:
            json.dump({"number": number, "title": title, "session_id": session_id, "pid": 0, **more}, f)

    def record(self, number: str) -> str:
        with open(os.path.join(registry.folder(number), registry.RECORD)) as f:
            return json.load(f)["session_id"]

    def write(self, number: str, name: str, text: str) -> None:
        path = os.path.join(registry.folder(number), name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def listing(self, root: str) -> list:
        return sorted(os.path.relpath(os.path.join(b, n), root) for b, _, ns in os.walk(root) for n in ns)

    def run_hook(self, module, words: Words) -> str:
        with mock.patch.object(hook, "words", lambda trigger: words), \
                mock.patch.object(hook, "done", mock.Mock(side_effect=lambda line, end=False: (_ for _ in ()).throw(Done(line)))):
            hook.answering = "PreToolUse"
            with self.assertRaises(Done) as got:
                module.main()
        return str(got.exception)

    # Guards: a claim on a held seat deleting the work its folder holds; a take-over of a seat
    # losing the work its folder holds, as a team plan waiting unclaimed in its own folder.
    def test_a_claim_keeps_every_seats_work_whole(self):
        before = self.listing(registry.folder("01"))
        line = self.run_hook(start, said({"session_id": "new-session", "cwd": self.top}, "01", "advisor"))
        self.assertEqual(self.listing(registry.folder("01")), before)
        self.assertIn("Nothing was deleted", line)
        self.assertIn("01 keep", line)
        self.assertEqual(self.record("01"),
                         "old-advisor-session")

        for name, text in (("planned", "01\n"), ("stages.json", '{"stages": []}\n'), ("launch.json", '{"rows": []}\n'),
                           ("missions/A1-one.md", "# A1\n"), ("night.md", "Night.\n")):
            self.write("40", name, text)
        registry.reserve("40")
        before = [n for n in self.listing(registry.folder("40")) if n != registry.RESERVED]
        # A session of its own: one session holds one seat.
        line = self.run_hook(start, said({"session_id": "night-session", "cwd": self.top}, "40", "night", "two"))
        self.assertNotIn("Nothing was", line)
        self.assertEqual(self.record("40"), "night-session")
        after = self.listing(registry.folder("40"))
        self.assertEqual([n for n in before if n not in after], [])
        with open(os.path.join(registry.folder("40"), "missions", "A1-one.md")) as f:
            self.assertEqual(f.read(), "# A1\n")

        before = self.listing(registry.folder("01"))
        with mock.patch.object(start, "end", lambda record: True):
            line = self.run_hook(start, said({"session_id": "new-session", "cwd": self.top}, "01", "keep"))
        self.assertIn("successfully took over 01-advisor", line)
        self.assertEqual(self.record("01"), "new-session")
        self.assertEqual(self.listing(registry.folder("01")), before)

    # Guards: seats 33 and 34, launched, then running this hook themselves: their records lost who launched them
    def test_a_session_claiming_its_own_number_again_keeps_who_launched_it(self):
        launched = ties.tie("30", {"30": {"session_id": "lead-session"}})
        self.seat("31", "mission-session", "31-drive-chain", **launched)
        self.run_hook(start, said({"session_id": "mission-session", "cwd": self.top}, "31", "drive", "chain"))
        with open(os.path.join(registry.folder("31"), registry.RECORD)) as f:
            self.assertEqual(ties.kept(json.load(f)), launched)

    # Guards: a session I opened by hand holding no number, and taking another seat's record for its own.
    def test_my_first_message_to_a_numberless_session_claims_it_a_number(self):
        def first(prompt: str, sid: str) -> str:
            event = {"hook_event_name": "UserPromptSubmit", "prompt": prompt, "session_id": sid,
                     "transcript_path": "", "cwd": self.top}
            with mock.patch.object(sys, "stdin", io.StringIO(json.dumps(event))), \
                    mock.patch.object(hook, "done", mock.Mock(side_effect=lambda line, end=False: (_ for _ in ()).throw(
                        Done(f"{hook.answering}: {line}")))):
                hook.answering = "UserPromptSubmit"
                try:
                    start.main()
                except Done as got:
                    return str(got)
                except SystemExit:
                    return ""
            return ""

        line = first("Help me with the settings page.", "fresh-session")
        number = registry.number_of("fresh-session", registry.entries())
        self.assertTrue(number, line)
        # My message goes through, told its number; nothing blocks it.
        self.assertEqual(line, f"{hook.ASIDE}: This session holds number {number}, claimed on my first message "
                               f"to it. Name it first: run the skill 0-session with exactly `{number} <one to "
                               "three words naming my message's subject>`. Then answer my message.")
        # A numbered session's messages claim nothing more.
        self.assertEqual(first("And the next step.", "fresh-session"), "")
        # A resume launches another session: this one claims nothing.
        self.assertEqual(first("/session-resume 23", "other-session"), "")
        self.assertFalse(registry.number_of("other-session", registry.entries()))
        # Guards: a stopped session, woken by a task notice before its /exit ran, seated as 03, its
        # /rename joining the /exit as "/exit/rename 03".
        registry.bury("stopped-session")
        self.assertEqual(first("<task-notification>done</task-notification>", "stopped-session"), "")
        self.assertFalse(registry.number_of("stopped-session", registry.entries()))

    # A ruled flow: 02 is my behaviour lead's seat, as 01 is my advisor's. An unnamed claim starts from 03.
    def test_an_unnamed_claim_takes_3_and_my_behaviour_lead_takes_2_or_hears_who_holds_it(self):
        event = lambda sid: {"session_id": sid, "cwd": self.top}  # noqa: E731
        line = self.run_hook(start, said(event("themes"), "themes"))
        print("unnamed:", line)
        self.assertIn("renamed to 03-themes", line)
        line = self.run_hook(start, said(event("lead"), "02", "behaviour-lead"))
        print("behaviour lead:", line)
        self.assertIn("renamed to 02-behaviour-lead", line)
        self.assertEqual(self.record("02"), "lead")
        with mock.patch.object(registry, "pid_of", lambda rec, *a: 1 if rec.get("session_id") == "lead" else 0):
            line = self.run_hook(start, said(event("other"), "02", "behaviour-lead"))
        print("02 held:", line)
        self.assertIn("02 is already held by a live session", line)
        self.assertEqual(self.record("02"), "lead")


if __name__ == "__main__":
    unittest.main(verbosity=2)
