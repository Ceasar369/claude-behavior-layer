#!/usr/bin/env python3
"""Check hooks/turn-reminder.py asks for the skipped step when my words correct a break, and never on a line my page's buttons type."""

import json
import os
import subprocess
import sys
import unittest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks", "turn-reminder.py")


def said(prompt: str) -> str:
    out = subprocess.run([sys.executable, HOOK], input=json.dumps({"prompt": prompt, "session_id": "made-up-id"}),
                         capture_output=True, text=True)
    return json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"] if out.stdout.strip() else ""


class TurnReminder(unittest.TestCase):
    # Guards: a correction whose skipped step goes unnamed.
    def test_a_correction_asks_its_skipped_step_and_a_button_line_never(self):
        for prompt in ("Why did you hand me that step again?", "I told you to price it first.",
                       "Never ask my permission for that."):
            self.assertIn("the step you skipped", said(prompt), prompt)
        for prompt in ("Go on with the docs.", "/clarify-items Side note: never again a Ruling here.",
                       "Resume the drive."):
            got = said(prompt)
            self.assertIn("Title: ", got, prompt)
            self.assertNotIn("the step you skipped", got, prompt)
        print("asked: three corrections; passed: plain words, Send's line with its note, the drive's resume")

    # Guards: a night run's red that no morning turn says.
    def test_the_advisor_s_first_turn_past_three_opens_on_the_night_line_once_a_day(self):
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("reminder", HOOK)
        hook = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hook)
        real = hook.roads.STATE
        hook.roads.STATE = tempfile.mkdtemp()
        self.addCleanup(setattr, hook.roads, "STATE", real)
        hook.roads.keep_night({"state": "skipped"})
        at_two, at_eight = (2026, 12, 11, 2, 0, 0, 0, 0, -1), (2026, 12, 11, 8, 0, 0, 0, 0, -1)
        self.assertEqual(hook.morning("01-advisor", at_two), "")
        self.assertEqual(hook.morning("07-docs", at_eight), "")
        self.assertEqual(hook.morning("01-advisor", at_eight),
                         "Open this turn with the night run's line, first: Night run: skipped, no code changed.")
        self.assertEqual(hook.morning("01-advisor", at_eight), "")

    # Guards: a driven session that finished asking me for its stop, never knowing its driver closes it.
    def test_a_driven_session_is_told_its_drivers_close_ends_its_finished_work(self):
        import importlib.util
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location("reminder", HOOK)
        hook = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hook)
        with patch.object(hook.successor, "driven", side_effect=lambda nn, *a: {"05": "04"}.get(nn, "")):
            self.assertEqual(hook.closer("05"), "Session 04 drives you. Finished → your move is "
                                                "\"Wait: session 04, my driver, closes me.\"")
            self.assertEqual(hook.closer("07"), "")

    # Bug: a driver wrote a turn at each wake with nothing new, 30 of its 55 moves the same: silent now, it is asked the list.
    def test_my_next_message_asks_the_list_of_the_wakes_handled_with_no_words(self):
        import tempfile

        def wake(line: str) -> dict:
            return {"type": "user", "origin": {"kind": "task-notification"}, "timestamp": "2026-12-18T17:36:25.000Z",
                    "message": {"role": "user", "content": f"<task-notification>\nWoke on 17.\n\n{line}\n\nRead it."}}
        me = {"type": "user", "message": {"role": "user", "content": "Go on."}}
        says = lambda *blocks: {"type": "assistant", "message": {"content": list(blocks)}}
        text, call = {"type": "text", "text": "Reading it."}, {"type": "tool_use", "name": "Read", "input": {}}
        path = os.path.join(tempfile.mkdtemp(), "t.jsonl")

        def asked(*records: dict) -> str:
            with open(path, "w") as f:
                f.write("".join(json.dumps(d) + "\n" for d in records))
            out = subprocess.run([sys.executable, HOOK], capture_output=True, text=True, input=json.dumps(
                {"prompt": "What now?", "session_id": "made-up-id", "transcript_path": path}))
            return json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"]
        # Its note before a tool call is no word to me; the turn that spoke is not listed.
        # Claude Code asks a turn with no text at all to speak, so a silent one says its line.
        for line in ("Still waiting on session 11.", "Still waiting on sessions 11 and 17."):
            got = asked(me, wake("17 · done · Action: type `/9-stop`."), says(text), says(call),
                        says({"type": "text", "text": line}), wake("16 · waits · Wait: session 02 closes me."), says(text))
            self.assertIn("handled these wakes with no words: ", got)
            self.assertIn("17 · done", got)
            self.assertNotIn("16 · waits", got)
        # A turn saying more than that line spoke.
        more = {"type": "text", "text": "Still waiting on session 11. Session 17 broke its build."}
        self.assertNotIn("with no words", asked(me, wake("17 · done · Done."), says(call), says(more)))
        # My last message answered, its wakes are said already: never listed twice.
        self.assertNotIn("with no words", asked(me, wake("17 · done · Done."), says(call), me, says(text)))

    # Guards: two Stop hooks ending one turn together, one lesson written over the other.
    def test_the_lessons_hooks_leave_together_all_reach_my_next_message_once(self):
        import tempfile
        project = tempfile.mkdtemp()
        env = {**os.environ, "CLAUDE_PROJECT_DIR": project}
        lib = os.path.join(os.path.dirname(os.path.dirname(HOOK)), "lib")
        code = "import sys; sys.path.insert(0, sys.argv[1]); import turn_lessons; turn_lessons.leave('made-up-id', *sys.argv[2:])"
        lines = [f"Your last turn had lesson {n}." for n in range(8)]
        started = [subprocess.Popen([sys.executable, "-c", code, lib, *batch], env=env)
                   for batch in ([lines[0]], lines[:4], lines[4:], lines[2:6])]
        for proc in started:
            proc.wait()
        out = subprocess.run([sys.executable, HOOK], capture_output=True, text=True, env=env,
                             input=json.dumps({"prompt": "What now?", "session_id": "made-up-id"}))
        got = json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"]
        for line in lines:
            self.assertEqual(got.count(line), 1, line)
        again = subprocess.run([sys.executable, HOOK], capture_output=True, text=True, env=env,
                               input=json.dumps({"prompt": "And now?", "session_id": "made-up-id"}))
        self.assertNotIn("lesson", json.loads(again.stdout)["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()
