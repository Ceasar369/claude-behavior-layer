#!/usr/bin/env python3
"""Check hooks/stale-move.py holds a Wait naming an idle session, a turn that set a timer, and a hand-off to a session another session drives."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(CLAUDE, "lib"))
import registry  # noqa: E402
import successor  # noqa: E402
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
stale.sits_idle = lambda nn: nn == "10"


def turn(move: str) -> str:
    return f"# Session 10 checked\n\nIt holds.\n\n**Your move**\n\n{move}"


def transcript(*calls) -> str:
    """A made-up transcript: my prompt, then one assistant record making CALLS, each (tool, input)."""
    path = os.path.join(tempfile.mkdtemp(), "t.jsonl")
    with open(path, "w") as f:
        f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "Go on."}}) + "\n")
        f.write(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": f"t{i}", "name": n, "input": given} for i, (n, given) in enumerate(calls)]}}) + "\n")
    return path


class GoneStops(unittest.TestCase):
    # Guards: a move asked me to stop a session I had already closed.
    def test_a_move_stopping_a_closed_session_is_held(self):
        with patch.object(stale.registry, "claude_records", return_value={}), \
                patch.object(stale.registry, "pid_of", side_effect=lambda rec, live: 4 if rec["number"] == "09" else 0):
            self.assertEqual(stale.gone_stops("Action: stop session 10. Type `/9-stop 10` here."), ["10"])
            self.assertEqual(stale.gone_stops("Action: stop session 09. Type `/9-stop 09` here."), [])
            self.assertEqual(stale.gone_stops("Action: stop sessions 09 and 22. Type `/9-stop 09 22` here."), ["22"])
            self.assertEqual(stale.gone_stops("Action: stop this session. Type `/9-stop`."), [])


class StaleMove(unittest.TestCase):
    # Guards: a session said another "still works" without reading it, and waited on it while it sat idle.
    def test_a_wait_naming_an_idle_session_is_held(self):
        got = stale.held(turn("Wait: session 10 still works."), "id-01")
        self.assertIn("Your Wait names session 10, which sits idle at its prompt", got)
        for move in ("Wait: session 09 finishes X6. Your ruling waits on session 10's wave 24.",
                     "Ruling: session 10 takes the fix.", "Wait: session 01's tests run."):
            self.assertEqual(stale.held(turn(move), "id-01"), "", move)
        print("held: a Wait on idle session 10; passed: a working session, a wave, a Ruling, its own number")

    # Guards: a session ended on "Answer: tell that session yes, in its pane.", and my page showed no button.
    def test_a_move_asking_me_to_tell_a_session_with_no_hand_off_is_held(self):
        got = stale.held(turn("Answer: tell session 09 yes, in its pane."), "id-01")
        self.assertIn('"Send to session 09."', got)
        handed = ("# Session 09 asks\n\nIt holds.\n\nSend to session 09.\n\n▼▼▼ START COPY ▼▼▼\n\nYes.\n\n"
                  "▲▲▲ END COPY ▲▲▲\n\n**Your move**\n\nAction: send the message above to session 09.")
        self.assertEqual(stale.held(handed, "id-01"), "")
        self.assertEqual(stale.held(turn("Ruling: I tell session 09 to follow its team."), "id-01"), "")
        got = stale.held(turn("Ruling: send my two feedbacks on session 09's page."), "id-01")
        self.assertIn('"Action: send my verdicts on session 09\'s page."', got)
        self.assertNotIn("End on a Wait", got)

    # Guards: the same turn set a five-minute check, polling what a wait would hear.
    def test_a_turn_setting_a_timer_is_held(self):
        for call in (("ScheduleWakeup", {"delaySeconds": 300}), ("CronCreate", {"cron": "*/5 * * * *"}),
                     ("Bash", {"command": "sleep 300; python3 .claude/tools/transcript.py new 10",
                               "run_in_background": True})):
            got = stale.held(turn("Wait: session 09 finishes X6. I answer its turn then."), "id-01",
                             transcript(call))
            self.assertIn("You set a timer this turn", got, call)
        heard = transcript(("Bash", {"command": "python3 .claude/tools/transcript.py wait --awake",
                                     "run_in_background": True}), ("Bash", {"command": "sleep 1"}))
        self.assertEqual(stale.held(turn("Wait: session 09 finishes X6. I answer its turn then."), "id-01", heard), "")
        print("held: ScheduleWakeup, CronCreate, a background sleep; passed: a wait, a foreground sleep")


def stop(text: str, active: bool = False) -> str:
    """The hook's answer as the made-up session's turn ends: its reason, or "" when it passes."""
    event = {"session_id": "id-01", "last_assistant_message": text, "stop_hook_active": active}
    out = io.StringIO()
    with contextlib.redirect_stdout(out), patch("sys.stdin", io.StringIO(json.dumps(event))):
        try:
            stale.main()
        except SystemExit:
            pass
    return json.loads(out.getvalue())["reason"] if out.getvalue() else ""


class Verdicts(unittest.TestCase):
    # Guards: my advisor said agree on four items in chat, placed its side note alone, and ended on
    # "send my verdicts". The page held none to send.
    def test_a_send_move_is_held_until_each_item_holds_its_verdict(self):
        mine = "agree\nby: 01"
        items = [{"n": n, "title": "Yes. It holds.", "proposed": ""} for n in ("11", "12", "13", "14")]
        items[3]["agree"] = "yes"  # Item 14 I answered myself: it needs no verdict.

        def page() -> None:
            os.makedirs(os.path.join(WORK, "10", "waves"), exist_ok=True)
            with open(os.path.join(WORK, "10", "waves", "wave-3.md"), "w") as f:
                f.write(waves.dump(3, {"sent": "", "proposed": "feedback\nby: 01\n> Order the browser tests."}, items))

        said = turn("Action: send my verdicts on session 10's page.")
        page()
        got = stop(said)
        self.assertIn("items 11, 12 and 13 hold no verdict signed 01", got)
        self.assertIn("propose NN --item N --agree|--feedback --by 01", got)
        items[0]["proposed"] = items[1]["proposed"] = mine
        page()
        # A second stop holds too, while one item still lacks its verdict.
        self.assertIn("item 13 holds no verdict signed 01", stop(said, active=True))
        # The move dropped, the turn ends: the item is named to me instead.
        self.assertEqual(stop(turn("Answer: item 13's check flagged my agree, quoted above."), active=True), "")
        items[2]["proposed"] = "agree\nby: 09\n" + mine
        page()
        self.assertEqual(stop(said), "")
        self.assertEqual(stop(said, active=True), "")
        print("held: items 11, 12 and 13 unsigned beside 01's side note; held again: item 13; let go: each item signed")


class Paused(unittest.TestCase):
    # Guards: a lead ended on "press Launch on rows BA, BB and BC" while its
    # own drive sat paused. My press launched nothing, and no turn of its had named the pause.
    def test_a_move_asking_a_launch_press_on_a_paused_drive_is_held(self):
        said = turn("Action: press Launch on rows BA, BB and BC, on 1100.")
        with patch.object(stale.drive, "state", side_effect=lambda nn: "paused" if nn == "01" else "running"):
            got = stop(said)
            self.assertIn("your drive is paused: my press launches nothing", got)
            self.assertIn("Say 'Resume the drive.'", got)
            self.assertEqual(stop(turn("Ruling: resume the drive when you choose. Say 'Resume the drive.'")), "")
        with patch.object(stale.drive, "state", return_value="running"):
            self.assertEqual(stop(said), "")
        print(f"held: {got.splitlines()[0]}")


HANDED = ("# Words for session 03\n\nSend to session 03.\n\n▼▼▼ START COPY ▼▼▼\n\nGo on with E2.\n\n"
          "▲▲▲ END COPY ▲▲▲\n\n**Your move**\n\nAction: send the words above to session 03.")


class Held(unittest.TestCase):
    # Guards: my advisor drafted a hand-off for me to send; the hook held it, since I had typed into
    # its reader lately, and no session drove it.
    def held(self, driver: str) -> str:
        with patch.object(successor, "driven", return_value=driver):
            return stale.held(HANDED, "id-01")

    def test_a_hand_off_to_a_session_another_drives_is_held(self):
        self.assertIn("Session 20 drives session 03. Say it to session 20, hand session 03 nothing.",
                      self.held("20"))

    def test_a_draft_for_a_session_no_one_else_drives_passes(self):
        for driver in ("", "01"):
            self.assertNotIn("drives session 03", self.held(driver), driver)


def asking(prompt: str) -> str:
    """A made-up transcript whose turn opens on my PROMPT."""
    path = os.path.join(tempfile.mkdtemp(), "t.jsonl")
    with open(path, "w") as f:
        f.write(json.dumps({"type": "user", "message": {"role": "user", "content": prompt}}) + "\n")
    return path


class Drafted(unittest.TestCase):
    # Guards: a session wrote the drafts I asked as Rulings.
    def test_a_turn_dropping_the_draft_i_asked_is_held(self):
        ruled = turn("Ruling: session 09 goes on with E2.")
        handed = HANDED.replace("03", "09")
        with patch.object(successor, "driven", return_value=""):
            got = stale.held(ruled, "id-01", asking("Draft the words for session 9 to go on."))
            self.assertIn("I asked a draft for session 09, and this turn hands none", got)
            self.assertEqual(stale.held(handed, "id-01", asking("Draft the words for session 9 to go on.")), "")
            for prompt in ("/clarify-items Side note: draft words for session 09.", "Go on with E2."):
                self.assertEqual(stale.held(ruled, "id-01", asking(prompt)), "", prompt)
        with patch.object(successor, "driven", return_value="20"):
            self.assertEqual(stale.held(ruled, "id-01", asking("Draft the words for session 09.")), "")
        print("held: a Ruling where I asked a draft; passed: its copy block, Send's line, a driven session")


if __name__ == "__main__":
    unittest.main()
