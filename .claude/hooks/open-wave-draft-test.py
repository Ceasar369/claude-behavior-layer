#!/usr/bin/env python3
"""Reason: a ruled flow. Check hooks/open-wave-draft.py holds a draft for a session whose wave waits on me, and passes one whose wave is sent or closed."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
SPEC = importlib.util.spec_from_file_location("open_wave_draft", os.path.join(HERE, "open-wave-draft.py"))
HOOK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HOOK)

# A made-up world. Seat 10 launched 07, 08 and 09. Seat 01 is
# another session. 07's wave 2 waits on me, 08's wave 1 was sent, 09's
# wave 3 closed from chat.
ROOT = tempfile.mkdtemp()
HOOK.registry.folder = lambda n: os.path.join(ROOT, n)
HELD = {"01": {"session_id": "one", "title": "01-ship"},
        "10": {"session_id": "ten", "title": "10-lead"},
        **{n: {"session_id": n, "title": f"{n}-work", **HOOK.ties.tie("10", {"10": {"session_id": "ten"}})}
           for n in ("07", "08", "09")}}
HOOK.registry.entries = lambda: HELD
HOOK.plans.owners = lambda held: {}
for nn, wave, head in (("07", 2, "sent:"), ("08", 1, "sent: 2026-12-09T21:20"),
                       ("09", 3, "sent: chat\nclosed: yes")):
    os.makedirs(os.path.join(ROOT, nn, "waves"))
    with open(os.path.join(ROOT, nn, "waves", f"wave-{wave}.md"), "w") as f:
        f.write(f"# Wave {wave}\n{head}\n\n## 1 · The settings page names both roles\nagree:\nfeedback:\n")


def draft(nn: str) -> str:
    """Seat 01's turn drafting session NN's answer in chat."""
    return (f"# Session {nn}'s answer\n\nThe settings page names both roles.\n\nSend to session {nn}.\n\n"
            "▼▼▼ START COPY ▼▼▼\n\nAgree item 1. The settings page names both roles.\n\n▲▲▲ END COPY ▲▲▲\n\n"
            f"**Your move**\n\nAction: send it to session {nn}.\n")


def turn(*commands: str) -> str:
    """A transcript: my prompt, then a turn running each command."""
    path = os.path.join(ROOT, f"turn-{len(os.listdir(ROOT))}.jsonl")
    with open(path, "w") as f:
        f.write(json.dumps({"type": "user", "message": {"content": "Answer session 07."}}) + "\n")
        for c in commands:
            f.write(json.dumps({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Bash", "input": {"command": c}}]}}) + "\n")
    return path


def stop(sid: str, said: str, active: bool = False, path: str = "") -> str:
    """The hook's answer at a turn's end: its reason, or "" when it passes."""
    event = {"session_id": sid, "last_assistant_message": said, "stop_hook_active": active, "transcript_path": path}
    out = io.StringIO()
    with contextlib.redirect_stdout(out), unittest.mock.patch("sys.stdin", io.StringIO(json.dumps(event))):
        try:
            HOOK.main()
        except SystemExit:
            pass
    return json.loads(out.getvalue())["reason"] if out.getvalue() else ""


class OpenWaveDraft(unittest.TestCase):
    # Guards: a session drafting another's answer in chat while that session's wave waits on me.
    def test_a_draft_for_an_open_wave_is_held_with_its_way_through(self):
        theirs = stop("one", draft("07"))
        self.assertIn("propose 07 --note --by 01", theirs)
        self.assertNotIn("--item", theirs)
        launcher = stop("ten", draft("07"))
        self.assertIn("propose 07 --item N --agree|--feedback --by 10", launcher)
        self.assertIn("propose 07 --note --by 10", launcher)
        print("held: session 07's open wave, its side note for 01, its items and side note for 10")

    def test_a_sent_or_closed_wave_an_unnamed_draft_and_a_second_stop_pass(self):
        self.assertEqual(stop("one", draft("08")), "")
        self.assertEqual(stop("one", draft("09")), "")
        self.assertEqual(stop("one", "# Answer drafted\n\nAgree item 1.\n"), "")
        self.assertEqual(stop("one", draft("07"), active=True), "")
        print("passed: sent wave 1, closed wave 3, a draft naming no session, a turn held once")

    # Guards: BB AI-1's gap: verdicts laid out in chat, as "Item 1: agree", passed with no hand-off shape.
    def test_verdicts_laid_out_in_chat_are_held_until_proposed(self):
        said = "# Session 07's wave\n\n**Item 1: agree.** The settings page names both roles.\n"
        held = stop("ten", said, path=turn())
        self.assertIn("Session 07's wave 2 waits on my page", held)
        self.assertIn("propose 07 --item N --agree|--feedback --by 10", held)
        # Proposed this turn, the same words pass. So do a sent wave, and a turn with no verdict.
        propose = "python3 .claude/tools/clarify-page.py propose 07 --item 1 --agree --by 10"
        self.assertEqual(stop("ten", said, path=turn(propose)), "")
        self.assertEqual(stop("ten", said.replace("07", "08"), path=turn()), "")
        self.assertEqual(stop("ten", "Session 07's wave waits on you.\n", path=turn()), "")
        # A propose run before my newest prompt clears nothing.
        old = turn(propose)
        with open(old, "a") as f:
            f.write(json.dumps({"type": "user", "message": {"content": "Go on."}}) + "\n")
        self.assertIn("wave 2 waits", stop("ten", said, path=old))
        print("held: item 1's verdict laid out in chat for 07; passed once proposed, sent, or with no verdict")


if __name__ == "__main__":
    unittest.main()
