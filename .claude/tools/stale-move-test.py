#!/usr/bin/env python3
"""Check hooks/stale-move.py holds a Ruling my agree already covers, and passes every new one."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(CLAUDE, "lib"))
import registry  # noqa: E402
import waves  # noqa: E402
from unittest.mock import patch  # noqa: E402

spec = importlib.util.spec_from_file_location("stale_move", os.path.join(CLAUDE, "hooks", "stale-move.py"))
stale = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stale)

# A made-up sessions folder: this session is 01; 09 and 10 run.
WORK = tempfile.mkdtemp()
for nn in ("01", "09", "10"):
    os.makedirs(os.path.join(WORK, nn))
    with open(os.path.join(WORK, nn, "record.json"), "w") as f:
        json.dump({"number": nn, "title": f"{nn}-made-up", "session_id": f"id-{nn}"}, f)
registry.WORK = WORK


def turn(move: str) -> str:
    return f"# Session 10 checked\n\nIt holds.\n\n**Your move**\n\n{move}"


def stop(text: str, active: bool = False, path: str = "") -> str:
    """The hook's answer as the made-up session's turn ends: its reason, or "" when it passes."""
    event = {"session_id": "id-01", "last_assistant_message": text, "stop_hook_active": active,
             "transcript_path": path}
    out = io.StringIO()
    with contextlib.redirect_stdout(out), patch("sys.stdin", io.StringIO(json.dumps(event))):
        try:
            stale.main()
        except SystemExit:
            pass
    return json.loads(out.getvalue())["reason"] if out.getvalue() else ""


# A wave's first item answered by feedback, then the turn that folded it, in their own words.
FEEDBACK = """Let me tell you exactly how I see it. This is an issue that I'm having with my actual flows that I'm trying to work on, which is that I'm having a hard time being able to define what I want to look at. Basically, I don't want to see everything on one map together, and even dividing it the way that you did is not good.

For me, the way that I see it is that when a session is working, or what I'm trying to represent here, is a series of dots. Each dot is basically a behavior that it will do or something that will do, and each rectangle that you displayed in here, a new point is like it's a roundabout. It's a corner store where different things can happen after that.

The way that I'm trying to see you use this is because I'd like to be able, in time, to be like, "Oh, in this case, if this fails, I'd like for this to happen. If this fails, I'd like this to happen." With time, I see this as being able to maintain.

Whenever a behavior fails, I'll have simply doctor add red dots in here. I'm like, "Hey, in this situation, it failed to do this. In this situation, it failed to do so." This way, implementing fixes at all times is so easy because I'm like, "Oh, here's a dot, here's all the situations, and we can fix it."

But I need you to understand the concept of what you're trying to display and the different things that we're trying to display."""
ASKED_WAVE = turn("Ruling: agree items 1 to 3, or correct item 1 first.")
FOLDED = """# Roundabouts, dots, and red failures

Wave 1 is closed: items 2 and 3 agreed. Your feedback on item 1 says this, as I understand it:

**1 · One roundabout at a time**

Never everything on one map, nor cut up my way.

**2 · A working session is a series of dots**

Each dot is one thing it does, or will do.

**3 · A rectangle is a roundabout**

From it, different things can happen next: item 2's "moment".

**4 · Each dot says what follows a failure**

You set it there: "if this fails, do this."

**5 · The doctor adds red dots**

Each real failure lands on the roundabout where it happened.

**6 · You fix from the red dot**

You open it, see every situation there, then rule the fix.

**7 · The same trouble sits in your product flows**

There too, choosing what to look at is hard.

So I was wrong that no dot leads anywhere.

**Your move**

"""


class Covered(unittest.TestCase):
    # Guards: after my Send, a turn restated my answers and asked me to agree them again before it drew.
    def spoken(self, before: str, mine: str, *calls, then: str = "") -> str:
        """A made-up transcript: a turn ending on BEFORE, then MINE, CALLS, each (tool, input), and a message THEN."""
        path = os.path.join(tempfile.mkdtemp(), "t.jsonl")
        use = [{"type": "tool_use", "id": f"t{i}", "name": n, "input": given} for i, (n, given) in enumerate(calls)]
        said = [("user", "Discuss it with me."), ("assistant", [{"type": "text", "text": before}]), ("user", mine),
                ("assistant", use or [{"type": "text", "text": "I read your answers first."}])]
        said += [("user", then)] if then else []
        with open(path, "w") as f:
            for role, content in said:
                f.write(json.dumps({"type": role, "timestamp": "2026-10-29T17:00:00.000Z",
                                    "message": {"role": role, "content": content}}) + "\n")
        return path

    def wave(self, number: int = 1, **head) -> None:
        folder = os.path.join(WORK, "01", "waves")
        os.makedirs(folder, exist_ok=True)
        self.addCleanup(shutil.rmtree, folder, True)
        items = [{"n": "1", "kind": "explaining", "title": "Your behaviour is dots firing together.", "feedback": FEEDBACK},
                 {"n": "2", "title": "Yes. Your behaviour is drawn as moments, never journeys.", "agree": "yes"},
                 {"n": "3", "title": "Yes. You open one real turn's dots.", "agree": "yes",
                  "decision": "You pick a session, then one of its turns."}]
        with open(os.path.join(folder, f"wave-{number}.md"), "w") as f:
            f.write(waves.dump(number, head, items))

    def test_a_ruling_asking_what_my_send_already_agreed_is_refused(self):
        self.wave(sent="yes", closed="yes", then="/4-prototype")
        path = self.spoken(ASKED_WAVE, "/4-prototype")
        again = 'Ruling: agree these seven, and I draw one roundabout: "A turn ends".'
        got = stop(FOLDED + again, path=path)
        self.assertIn("My agree already covers it. Do it now", got)
        print("refused:", again, "→", got.splitlines()[0])
        for asked in ("Ruling: agree items 2 and 3.", "Ruling: you open one real turn's dots."):
            self.assertIn("already covers it", stop(turn(asked), path=path), asked)
        # A list of new choices, pointed at in the same words, is still mine to rule.
        listed = ("# Three choices for the server\n\nThe nightly backup moves to another vendor.\n\nOld reports are "
                  "deleted after one year.\n\nEach page keeps its own texts.\n\n**Your move**\n\nRuling: agree these three.")
        self.assertEqual(stop(listed, path=path), "")
        for new in ("Ruling: agree these seven, and I delete the old prototypes.", "Ruling: I delete the three journeys prototypes.", "Ruling: you never open one real turn's dots.",
                    "Ruling: the doctor writes its red dots every night.", "Ruling: agree this plan and its four finish lines.",
                    "Ruling: agree items 4 to 6, on my page.", "Wait: my agent draws the roundabout."):
            self.assertEqual(stop(FOLDED + new, path=path), "", new)
            print("passed:", new)

    def test_a_new_wave_or_work_done_since_my_send_passes(self):
        again = FOLDED + "Ruling: agree these seven."
        self.wave(sent="yes", closed="yes", then="/4-prototype")
        self.assertIn("already covers it", stop(again, path=self.spoken(ASKED_WAVE, "/4-prototype")))
        drawn = self.spoken(ASKED_WAVE, "/4-prototype", ("Write", {"file_path": "/tmp/a/drawing.tsx", "content": "x"}))
        self.assertEqual(stop(again, path=drawn), "")
        self.assertEqual(stop(again, path=self.spoken(ASKED_WAVE, "What is a dot?")), "")
        self.assertEqual(stop(again, path=self.spoken(ASKED_WAVE, "/4-prototype", then="No, do not draw yet.")), "")
        self.wave(number=2)
        self.assertEqual(stop(again, path=self.spoken(ASKED_WAVE, "/4-prototype")), "")

    def test_a_ruling_asking_what_my_yes_already_agreed_is_refused(self):
        was = turn("Ruling: I rename the themes page, then close its wave.")
        path = self.spoken(was, "agreed")
        for asked in ("Ruling: I rename the themes page.", "Ruling: say yes, and I rename the themes page now."):
            self.assertIn("already covers it", stop(turn(asked), path=path), asked)
        for new in ("Ruling: I delete the themes page.", "Ruling: I rename two themes pages."):
            self.assertEqual(stop(turn(new), path=path), "", new)
        # Held once, the turn then ends: a hold misread never loops.
        with open(path, "a") as f:
            f.write(json.dumps({"type": "user", "isMeta": True, "message": {
                "role": "user", "content": "Stop hook feedback:\nMy agree already covers it."}}) + "\n")
        self.assertEqual(stop(turn("Ruling: I rename the themes page."), active=True, path=path), "")
        self.assertEqual(stop(turn("Ruling: I rename the themes page."), path=self.spoken(was, "no, not yet")), "")


if __name__ == "__main__":
    unittest.main()
