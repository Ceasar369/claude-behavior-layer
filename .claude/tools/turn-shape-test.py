#!/usr/bin/env python3
"""Check hooks/turn-shape.py holds an advisor's command to type that names no session."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks", "turn-shape.py")
# Every run counts its holds in this made-up project, never the real one.
PROJECT = tempfile.mkdtemp()
LIB = os.path.join(os.path.dirname(os.path.dirname(HOOK)), "lib")
# Runs the hook with a made-up sessions folder in the real one's place.
SEATED = ("import runpy, sys; sys.path.insert(0, sys.argv[2]); import registry; "
          "registry.WORK = sys.argv[3]; runpy.run_path(sys.argv[1], run_name='__main__')")

GOOD = """# Hook built

The hook holds three faults.

It names each sentence it counted.

**Done**
- `.claude/hooks/turn-shape.py`: the hook.

**Your move**
Ruling: keep the hook."""


def run(message: str, active: bool = False, transcript: str = "", session: str = "made-up-id",
        seats: str = "") -> str:
    event = {"last_assistant_message": message, "stop_hook_active": active, "session_id": session,
             "transcript_path": transcript}
    command = [sys.executable, "-c", SEATED, HOOK, LIB, seats] if seats else [sys.executable, HOOK]
    out = subprocess.run(command, input=json.dumps(event), capture_output=True, text=True,
                         env={**os.environ, "CLAUDE_PROJECT_DIR": PROJECT})
    return json.loads(out.stdout)["reason"] if out.stdout.strip() else ""


class TurnShape(unittest.TestCase):
    # Guards: a command typed into the advisor's own pane by a hand-off naming no session.
    def test_an_advisor_command_names_its_session(self):
        seats = os.path.join(PROJECT, "seats")
        os.makedirs(os.path.join(seats, "01"))
        with open(os.path.join(seats, "01", "record.json"), "w") as f:
            json.dump({"number": "01", "title": "01-advisor", "session_id": "advisor-id"}, f)
        said = "1. Type `/handover-prepare` in session 07.\n2. Type `/handover-resume 07`.\n\nType `/9-session-stop`."
        reason = run(GOOD.replace("It names each sentence it counted.", said), session="advisor-id", seats=seats)
        self.assertIn("\"Type `/handover-resume 07`.\" types into the advisor's own pane.", reason)
        self.assertEqual(reason.count("types into the advisor's own pane"), 1, reason)
        print("held: an advisor's command naming no session; its own stop passes")

    # Guards: a turn titled by its item or verdict, as seven misread ones were, 22 to 26 November.
    def test_a_title_names_its_subject(self):
        for title in ("Item 17: agree", "Items 6 to 8", "Item 7 becomes feedback", "Item 2: take"):
            self.assertIn("names an item or a verdict", run(GOOD.replace("Hook built", title)), title)
        for title in ("Hook built", "Session 20's dot explained", "Four checks, one finding"):
            self.assertEqual(run(GOOD.replace("Hook built", title)), "", title)
        print("held: a title naming an item or verdict; a subject passes")

    # Guards: a long sentence handed to another session, which turn-shape skipped before.
    def test_a_hand_off_keeps_the_limit(self):
        long = "Please read the whole plan file again and then tell me every place where the stage order is wrong."
        handed = f"Send to session 07.\n\n▼▼▼ START COPY ▼▼▼\n\n{long}\n\n▲▲▲ END COPY ▲▲▲"
        self.assertIn("handed to another session, has 19 words", run(GOOD.replace("It names each sentence it counted.", handed)))
        command = f"Paste this line into Terminal.\n\n▼▼▼ START COPY ▼▼▼\n\n{long}\n\n▲▲▲ END COPY ▲▲▲"
        self.assertEqual(run(GOOD.replace("It names each sentence it counted.", command)), "")
        print("held: a long hand-off sentence; any other copy block passes")


if __name__ == "__main__":
    unittest.main()
