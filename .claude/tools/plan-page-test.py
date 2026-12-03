#!/usr/bin/env python3
"""Check the Plan page's presses and its queue.

Type and a paste type into the right pane, a press it cannot take is
refused in a sentence, and Auto-send stays off while written.

  plan-page-test.py [Presses|Needs]
"""

import contextlib
import importlib.util
import io
import json
import os
import sys
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("plan_page_test", os.path.join(HERE, "plan-page.py"))
plan_page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan_page)
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import trial  # noqa: E402

# The made-up plan's missions, as lib/trial.py's world holds them.
A1 = {"id": "A1", "name": "trial work", "session": "11", "title": "11-trial-work", "queued": "2026-11-01T08:59:00"}
A2 = {"id": "A2", "name": "later work"}
A3 = {"id": "A3", "name": "gone work", "session": "12", "title": "12-gone-work", "queued": "2026-11-01T08:58:00"}
MOVES = ("# Wave 1 answered · read to 2026-11-01T09:00:00\n\n## Your moves\n1. Send the words below.\n\n"
         "Send to session 05.\n> Hello, session 05.\n\n## Item 1 · agree\n> It holds.\n\n## Item 2 · feedback\n> Not yet.\n")
# Each state a test asks for by name: the plan, and A1's answer.
STATES = {
    "a": ([("Stage A", [A1, A2, A3])], "# Holds\n\nIt holds.\n"),
    "b": ([("Stage A", [A1, A2, A3])], MOVES),
}


def put(w, name: str) -> None:
    """State `name`, written into the made-up folder, each file swapped whole."""
    stages, said = STATES[name]
    folder = os.path.join(w.work, "10")
    mission = os.path.join(folder, "missions", "A1-trial-work.md")
    stages = [{"name": s, "missions": [{**m, "file": mission} if m["id"] == "A1" else m for m in ms]}
              for s, ms in stages]
    registry.rewrite(os.path.join(folder, plans.PLAN), json.dumps({"stages": stages}, indent=1) + "\n")
    registry.rewrite(os.path.join(folder, "answers", "A1.md"), said)


def set_up(w) -> None:
    """The made-up folder, ready for the page."""
    w.put("10", "missions/A1-trial-work.md", "# A1 — trial work\n\n" + "".join(f"Line {i} of the mission.\n"
                                                                              for i in range(200)))
    w.put("10", "missions/A1-objectives.md", "# A1 · objectives\n\n- [ ] It holds.\n")
    put(w, "a")


class Presses(unittest.TestCase):
    """Each press on the made-up plan, its pane stood in for."""

    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)
        set_up(self.w)
        self.typed = []
        for p in (patch.object(panes, "say", lambda pane, line, **more: self.typed.append((pane, line, more)) or True),
                  patch.object(page, "typable", lambda nn, ok: ("", self.w.held.get(nn, {}), f"pane-{nn}"))):
            p.start()
            self.addCleanup(p.stop)

    def press(self, **form):
        got = plan_page.take("10", {k: [v] for k, v in form.items()})
        return got.outside() if isinstance(got, serve.Typing) else got

    # Guards: typing into the team lead's pane, never sending a line I only asked typed
    def test_type_leaves_the_line_unsent_in_the_team_leads_pane(self):
        self.assertEqual(self.press(act="type", id="A1"), "")
        self.assertEqual(self.typed, [("pane-10", "/team-answer A1 11-trial-work ", {"enter": False})])

    # Guards: pasted words typed into the wrong session's pane
    def test_a_paste_types_into_the_pane_its_move_names(self):
        put(self.w, "b")
        key = plan_page.sign("Hello, session 05.")
        self.assertEqual(self.press(act="paste", id="A1", key=key, send="yes"), "")
        self.assertEqual(self.typed, [("pane-05", "Hello, session 05.", {"enter": True})])

    # Guards: a press from a stale page, naming nothing the plan holds, still typing into a pane
    def test_what_names_nothing_the_plan_holds_types_nothing(self):
        for form in ({"act": "type", "id": "Z9"}, {"act": "drive", "id": "Z9"}, {"act": "stage", "id": "Q"},
                     {"act": "paste", "id": "A1", "key": "no-such-key"}):
            self.assertRegex(self.press(**form), r"^Nothing to type for .*Reload the page\.$", form)
        self.assertEqual(self.typed, [])

    # Guards: the refusal to type into a pane that cannot take it, a dialog among them
    def test_a_pane_that_cannot_take_typing_is_said(self):
        with patch.object(page, "typable", lambda nn, ok: (f"Session {nn} shows a dialog. Nothing was typed.", {}, "")):
            self.assertEqual(self.press(act="type", id="A1"), "Session 10 shows a dialog. Nothing was typed.")
        self.assertEqual(self.typed, [])

    # Guards: a half-written switch read as on, so lines get typed while Auto-send is off
    def test_a_read_during_a_write_never_flips_auto_send_on(self):
        """Auto-send is off. Each moment while a press writes it off again,
        a read finds it off: a file torn half-written reads as unread, which is on."""
        self.press(act="auto", id="off")
        self.assertFalse(plan_page.auto_on("10"))
        reads = []
        dump, replace = json.dump, os.replace

        def read_then(real):
            def go(*a, **k):
                reads.append(plan_page.auto_on("10"))
                return real(*a, **k)
            return go
        with patch.object(json, "dump", read_then(dump)), patch.object(os, "replace", read_then(replace)):
            self.press(act="auto", id="off")
        self.assertTrue(reads, "the write was never watched")
        self.assertEqual(reads, [False] * len(reads), "a read during the write found auto-send on")
        self.assertFalse(plan_page.auto_on("10"))


# A plan by need, on the made-up folder: A1 runs, A2 stopped and checked,
# A3 stopped unchecked. Stage B's missions need them, B4 held by my word
# too, and a pause after stage B holds C1.
A2_DONE = {"id": "A2", "name": "done work", "session": "19", "title": "19-done-work"}
A3_UNCHECKED = {"id": "A3", "name": "unchecked work", "session": "18", "title": "18-unchecked-work"}
HOLD = "Write it once the look is picked."
NEEDS = [("Stage A", [A1, A2_DONE, A3_UNCHECKED], False),
         ("Stage B", [{"id": "B1", "name": "ready work", "needs": [{"on": "A2", "result": "the done work"}]},
                      {"id": "B2", "name": "waiting work", "needs": [{"on": "A1", "file": ".claude/tools/drive.py"}]},
                      {"id": "B3", "name": "unchecked need", "needs": [{"on": "A3", "result": "the unchecked work"}]},
                      {"id": "B4", "name": "held work", "needs": [{"on": "A2", "result": "the done work"},
                                                                  {"on": "A2", "word": HOLD}]}], True),
         ("Stage C", [{"id": "C1", "name": "last work", "needs": [{"on": "B1", "result": "the ready work"}]}], False)]


class Needs(unittest.TestCase):
    """The plan page's queue follows lib/needs.py."""

    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)
        plan_page.KEPT.clear()
        self.addCleanup(plan_page.KEPT.clear)
        set_up(self.w)
        folder = os.path.join(self.w.work, "10")
        stages = [{"name": s, **({"pause": True} if pause else {}),
                   "missions": [{**m, "file": os.path.join(folder, "missions", "A1-trial-work.md")}
                                if m["id"] == "A1" else m for m in ms]} for s, ms, pause in NEEDS]
        registry.rewrite(os.path.join(folder, plans.PLAN), json.dumps({"stages": stages}, indent=1) + "\n")
        registry.rewrite(os.path.join(folder, "answers", "A2.md"), "# Holds\n\nIt holds.\n")

    def run_main(self, *words) -> tuple:
        out = io.StringIO()
        with patch.object(sys, "argv", ["plan-page.py", *words]), contextlib.redirect_stdout(out):
            try:
                plan_page.main()
                code = 0
            except SystemExit as e:
                code = e.code
        return out.getvalue(), code

    # Guards: queue refusing to launch a mission whose need is not done
    def test_queue_refuses_a_mission_not_ready_and_queues_one_ready(self):
        said, code = self.run_main("queue", "10", "B2")
        self.assertEqual((said, code), ("B2 is not ready: A1 still runs. Nothing queued.\n", 1))
        self.assertNotIn("queued", plans.mission("10", "B2"))
        said, code = self.run_main("queue", "10", "B1")
        self.assertEqual(code, 0)
        self.assertIn("B1 queued at", said)


if __name__ == "__main__":
    unittest.main()
