#!/usr/bin/env python3
"""Check behaviour-doctor.py's usage, feedback, writers and whole-layer window, over made-up transcripts and folders."""

import datetime
import importlib.util
import json
import os
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("doctor", os.path.join(HERE, "behaviour-doctor.py"))
DOCTOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DOCTOR)

PROTOCOL = "knowledge/0010-playbook/0013-thinking/protocol-made-up.md"
NOW = datetime.datetime.now(datetime.timezone.utc)


def at(minutes: int) -> str:
    return (NOW + datetime.timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def tool(name: str, given: dict) -> dict:
    return {"type": "assistant", "timestamp": at(-5),
            "message": {"content": [{"type": "tool_use", "name": name, "input": given}]}}


def said(text: str, minutes: int = -4) -> dict:
    return {"type": "assistant", "timestamp": at(minutes), "message": {"content": [{"type": "text", "text": text}]}}


def mine(text: str, minutes: int = -3) -> dict:
    return {"type": "user", "timestamp": at(minutes), "message": {"content": text}}


def typed(skill: str) -> dict:
    return mine(f"<command-name>/{skill}</command-name>\n<command-message>{skill}</command-message>\n"
                "<command-args></command-args>")


class Transcripts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, records: list, age_days: float = 0) -> str:
        path = os.path.join(self.tmp.name, name + ".jsonl")
        with open(path, "w") as f:
            f.write("\n".join(json.dumps(r) for r in records) + "\n")
        if age_days:
            then = time.time() - age_days * 86400
            os.utime(path, (then, then))
        return path


class Usage(Transcripts):
    """A protocol read by cat counts, one read by grep does not, a typed skill counts apart, and an old transcript is skipped."""

    def count(self, paths: list) -> tuple:
        return DOCTOR.counted(paths, {"protocol-made-up"}, time.time() - 7 * 86400)

    def test_a_cat_read_counts_and_a_grep_read_does_not(self):
        cat = self.write("cat", [tool("Bash", {"command": f"cat {PROTOCOL}"})])
        grep = self.write("grep", [tool("Bash", {"command": f"grep -n rule {PROTOCOL}"})])
        read = self.write("read", [tool("Read", {"file_path": f"/x/{PROTOCOL}"})])
        seen, reads, _, _ = self.count([cat, grep, read])
        self.assertEqual(seen, 3)
        self.assertEqual(reads["protocol-made-up"], {cat, read})

    def test_a_typed_skill_counts_apart_from_a_called_one(self):
        called = self.write("called", [tool("Skill", {"skill": "7-behaviour"})])
        by_me = self.write("typed", [typed("7-behaviour")])
        _, _, calls, typings = self.count([called, by_me])
        self.assertEqual(calls["7-behaviour"], {called})
        self.assertEqual(typings["7-behaviour"], {by_me})

    def test_a_transcript_older_than_the_window_is_skipped(self):
        old = self.write("old", [tool("Bash", {"command": f"cat {PROTOCOL}"})], age_days=9)
        seen, reads, _, _ = self.count([old])
        self.assertEqual(seen, 0)
        self.assertFalse(reads["protocol-made-up"])


class Feedback(Transcripts):
    """Each session I wrote to takes one file, my words beside its own; a session without my words takes none."""

    def test_only_a_session_holding_my_words_writes_a_file(self):
        spoken = self.write("spoken", [said("I landed the fix."), mine("Wrong: the doctor never ran.")])
        silent = self.write("silent", [said("Working."), tool("Skill", {"skill": "team-drive"})])
        state = os.path.join(self.tmp.name, "state")
        keep = (DOCTOR.transcripts.since, DOCTOR.transcripts.title_of, DOCTOR.folder)
        DOCTOR.transcripts.since = lambda t, agents=False: [spoken, silent]
        DOCTOR.transcripts.title_of = lambda p: os.path.basename(p)[:-6]
        DOCTOR.folder = lambda nn: state
        try:
            line = DOCTOR.feedback("99", NOW - datetime.timedelta(hours=1))
        finally:
            DOCTOR.transcripts.since, DOCTOR.transcripts.title_of, DOCTOR.folder = keep
        files = os.listdir(os.path.join(state, "feedback"))
        self.assertEqual(files, ["spoken.md"])
        with open(os.path.join(state, "feedback", "spoken.md")) as f:
            text = f.read()
        self.assertIn("SESSION BEFORE: I landed the fix.", text)
        self.assertIn("ME: Wrong: the doctor never ran.", text)
        self.assertIn("1 messages to 1 sessions", line)

    def test_a_message_before_the_last_checkup_is_left_out(self):
        path = self.write("early", [said("Done."), mine("Old words.", minutes=-120)])
        self.assertEqual(DOCTOR.owner_messages(path, NOW - datetime.timedelta(hours=1)), [])


class Landings(Transcripts):
    """A fix built in a session's copy, then landed through fix.py, names that session as its writer."""

    def test_a_copy_built_landing_names_its_writer(self):
        # Guards: bundles built in copies and landed reaching no checker
        root = DOCTOR.transcripts.ROOT
        copy, a, b = root + "-fix-15/", ".claude/tools/a.py", ".claude/tools/b.py"
        built = self.write("built", [
            tool("Write", {"file_path": copy + a, "content": "a"}),
            tool("Write", {"file_path": copy + ".claude/tools/only-in-the-copy.py", "content": "c"}),
            tool("Bash", {"command": f"cd {copy} && python3 make-b.py"}),
            tool("Bash", {"command": "python3 .claude/tools/fix.py land 15 2>&1 | tail -1"})])
        live = self.write("live", [tool("Edit", {"file_path": os.path.join(root, a)})])
        record = os.path.join(self.tmp.name, "landed.jsonl")
        with open(record, "w") as f:
            f.write(json.dumps({"session": "15", "transcript": built, "at": at(-5), "files": [b]}) + "\n")
        with patch.object(DOCTOR.transcripts, "since", lambda t, agents=False: [built, live]), \
                patch.object(DOCTOR.transcripts, "LANDED", record, create=True):
            found = DOCTOR.writers(NOW - datetime.timedelta(hours=1), {a: a, b: b})
        self.assertEqual(found, {built: {a, b}, live: {a}})


class WholeLayer(unittest.TestCase):
    """open NN all lists every layer file, and no stack file."""

    def test_the_whole_window_lists_no_stack_file(self):
        with tempfile.TemporaryDirectory() as root:
            for path in ("CLAUDE.md", ".claude/tools/a.py", ".claude/state/sessions/01/x.md",
                         "knowledge/0010-playbook/playbook-MOC.md", DOCTOR.OUTSIDE + "the-look.md"):
                os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
                open(os.path.join(root, path), "w").close()
            keep = DOCTOR.ROOT
            DOCTOR.ROOT = root
            try:
                listed = sorted(p for _, p, _ in DOCTOR.layer_files())
            finally:
                DOCTOR.ROOT = keep
        self.assertEqual(listed, [".claude/tools/a.py", "CLAUDE.md", "knowledge/0010-playbook/playbook-MOC.md"])


if __name__ == "__main__":
    unittest.main()
