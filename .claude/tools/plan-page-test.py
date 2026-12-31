#!/usr/bin/env python3
"""Check the Plan page's presses and its queue."""

import contextlib
import csv
import html
import importlib.util
import io
import json
import os
import re
import sys
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("plan_page_test", os.path.join(HERE, "plan-page.py"))
plan_page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan_page)
import drive  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import trial  # noqa: E402

# The made-up plan's missions, named as a plan is today: stages 1 and 2, missions in two letters.
# AM waits on me, AN is gone and holds its lead's answer, AP is not started.
AM = {"id": "AM", "name": "trial work", "session": "11", "title": "11-trial-work", "queued": "2026-11-01T08:59:00"}
AN = {"id": "AN", "name": "gone work", "session": "12", "title": "12-gone-work", "queued": "2026-11-01T08:58:00"}
AP = {"id": "AP", "name": "later work"}
MOVES = ("# Holds\n\n## Your moves\n1. Send to session 05.\n\n> Hello, session 05.\n")
WAVE = "# Wave 1\n\n## 1 · Yes.\nquestion: Who reads it?\nagree:\nfeedback:\n"
# A button as drawn: its press, then its words.
BUTTON = re.compile(r'<button class="btn[^>]*onclick="[^"]*?pressType\(this,([^"]*)\)"[^>]*>(.*?)</button>')


def set_up(w) -> None:
    """The made-up plan in team lead 10's folder, its mission 11 idle on a wave of mine."""
    w.session("11", "trial-work")
    w.put("11", "waves/wave-1.md", WAVE)
    mission = w.put("10", "missions/AM-trial-work.md", "# AM — trial work\n\nA line of the mission.\n")
    w.put("10", "answers/AN.md", MOVES)
    w.put("10", plans.PLAN, json.dumps({"stages": [{"name": "Stage 1", "missions": [{**AM, "file": mission}, AN]},
                                                   {"name": "Stage 2", "missions": [AP]}]}))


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

    # Guards: a lead handed the asks of a session I think with; a mission waiting on my ruling that nobody launches.
    def test_a_session_i_think_with_reaches_its_lead_only_for_a_mission_its_ruling_frees(self):
        ruling = "Who reads it is settled."
        file = os.path.join(self.w.work, "10", "missions", "AM-trial-work.md")
        am = {**AM, "file": file, "protocol": plans.THINKING}
        ba = {"id": "BA", "name": "next thinking", "protocol": plans.THINKING, "needs": [{"on": "AM", "ruling": ruling}]}
        self.w.put("10", plans.PLAN, json.dumps({"stages": [{"name": "Stage 1", "missions": [am]},
                                                            {"name": "Stage 2", "missions": [ba]}]}))
        self.addCleanup(plan_page.TOLD.clear)
        self.assertEqual(plan_page.need("10", am, self.w.held), "with you")
        self.w.put("10", "missions/AM-objectives.md", f"- [ ] {ruling}\n")
        plan_page.ruling("11")
        self.assertEqual(self.typed, [])
        self.w.put("10", "missions/AM-objectives.md", f"- [x] {ruling}\n")
        plan_page.ruling("11")
        plan_page.ruling("11")
        self.assertEqual([line for _, line, _ in self.typed], ["/1-team ruled BA in session 11"])

    def buttons(self) -> dict:
        """Each typing button the page draws, by its words, as the form its press posts."""
        out = {}
        for args, words in BUTTON.findall(plan_page.drawn("10")):
            k, send, key, act = (next(csv.reader([args], quotechar="'", skipinitialspace=True)) + ["", ""])[:4]
            words = html.unescape(re.sub(r"<[^>]+>", "", words))
            out[words] = {"act": act or "paste", "id": k, "key": key, "send": "yes" if send == "true" else ""}
        return out

    # Guards: a button answering "Not typed" at every press, on each plan named as today's are.
    def test_each_button_left_types_its_exact_line_in_its_session(self):
        lead = {"Drive": "/1-team drive plan", "Pause": "Pause the drive.", "Resume": "Resume the drive."}
        for state, word in (("", "Drive"), ("running", "Pause"), ("paused", "Resume"), ("ended", "Drive")):
            with self.subTest(state=state):
                self.w.put("10", drive.FILE, json.dumps({"drive": "plan" if state else "", "state": state}))
                self.typed.clear()
                shown = self.buttons()
                self.assertEqual({words: self.press(**form) for words, form in shown.items()}, dict.fromkeys(shown, ""))
                self.assertEqual(dict(zip(shown, self.typed)), {
                    word: ("pane-10", lead[word], {"enter": True}),
                    "Ask session 10 what to answer": ("pane-10", "/team-answer AM 11-trial-work", {"enter": True}),
                    "Type": ("pane-05", "Hello, session 05.", {"enter": False}),
                    "Send to 05": ("pane-05", "Hello, session 05.", {"enter": True})})

    # Guards: a part's drive hiding the plan's Drive; a paused one offering Drive, which leaves it paused.
    def test_a_drive_of_one_mission_still_offers_the_whole_plans(self):
        for state, word in (("running", "Drive"), ("paused", "Resume")):
            self.w.put("10", drive.FILE, json.dumps({"drive": "AM", "state": state}))
            self.assertEqual([b for b in self.buttons() if b in ("Drive", "Pause", "Resume")], [word])

    # Guards: a button asking what to answer on a mission asking nothing; none on a session I think with, which asks me.
    def test_only_a_mission_waiting_on_me_shows_its_ask(self):
        ask = "Ask session 10 what to answer"
        self.assertIn(ask, self.buttons())
        self.w.session("11", "trial-work", "busy")
        os.remove(os.path.join(self.w.work, "11", "waves", "wave-1.md"))
        self.assertNotIn(ask, self.buttons())
        self.w.session("11", "trial-work")
        self.w.put("11", "waves/wave-1.md", WAVE)
        plans.change("10", lambda p: p["stages"][0]["missions"][0].update(protocol=plans.THINKING))
        self.assertIn(ask, self.buttons())
        self.w.put("11", "waves/wave-1.md", WAVE.replace("agree:", "agree: yes"))
        self.assertEqual([b for b in self.buttons() if "answer" in b], ["Send answers to mission AM"])

    # Guards: a refused press leaving "Drive" on a button that pauses, as a redraw kept the old node.
    def test_each_drive_button_is_its_own_node(self):
        ids = {re.search(r'id="([^"]+)"', drive.control("10", {"drive": "plan", "state": s}))[1]
               for s in ("", "running", "paused")}
        self.assertEqual(len(ids), 3)

    # Guards: a finished mission told to nobody, its lead driving nothing.
    def test_a_finished_mission_waits_on_me_only_with_no_drive(self):
        os.remove(os.path.join(self.w.work, "11", "waves", "wave-1.md"))
        with patch.object(plan_page, "need", lambda nn, m, held: "check"):
            owed = lambda: [k for k, *_ in plan_page.due("10", self.w.held, registry.claude_records(), None)]
            self.assertIn("AM", owed())
            self.w.put("10", drive.FILE, json.dumps({"drive": "plan", "state": "running"}))
            self.assertEqual(owed(), [])

    # Guards: a press from a stale page, naming nothing the plan holds, still typing into a pane;
    # the refusal to type into a pane that cannot take it, a dialog among them.
    def test_a_press_it_cannot_take_types_nothing(self):
        for form in ({"act": "ask", "id": "ZZ"}, {"act": "paste", "id": "AN", "key": "no-such-key"},
                     {"act": "paste", "id": "../10/answers/AN", "key": plan_page.sign("Hello, session 05.")}):
            self.assertRegex(self.press(**form), r"^Nothing was typed\. ", form)
        for act in ("stage", "drive", "auto", "type"):
            self.assertRegex(self.press(act=act, id="AM"), r"^This button does nothing here", act)
        self.assertEqual(self.typed, [])
        with patch.object(page, "typable", lambda nn, ok: (f"Session {nn} shows a dialog. Nothing was typed.", {}, "")):
            self.assertEqual(self.press(act="ask", id="AM"), "Session 10 shows a dialog. Nothing was typed.")
        self.assertEqual(self.typed, [])


# A plan by need, on the made-up folder: AM runs, AN stopped and checked,
# AO stopped unchecked. Stage 2's missions need them, BD held by my word
# too, and a pause after stage 2 holds CA.
AN_DONE = {"id": "AN", "name": "done work", "session": "19", "title": "19-done-work"}
AO_UNCHECKED = {"id": "AO", "name": "unchecked work", "session": "18", "title": "18-unchecked-work"}
HOLD = "Write it once the look is picked."
NEEDS = [("Stage 1", [AM, AN_DONE, AO_UNCHECKED], False),
         ("Stage 2", [{"id": "BA", "name": "ready work", "needs": [{"on": "AN", "result": "the done work"}]},
                      {"id": "BB", "name": "waiting work", "needs": [{"on": "AM", "file": ".claude/tools/drive.py"}]},
                      {"id": "BC", "name": "unchecked need", "needs": [{"on": "AO", "result": "the unchecked work"}]},
                      {"id": "BD", "name": "held work", "needs": [{"on": "AN", "result": "the done work"},
                                                                  {"on": "AN", "word": HOLD}]}], True),
         ("Stage 3", [{"id": "CA", "name": "last work", "needs": [{"on": "BA", "result": "the ready work"}]}], False)]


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
                   "missions": [{**m, "file": os.path.join(folder, "missions", "AM-trial-work.md")}
                                if m["id"] == "AM" else m for m in ms]} for s, ms, pause in NEEDS]
        registry.rewrite(os.path.join(folder, plans.PLAN), json.dumps({"stages": stages}, indent=1) + "\n")
        registry.rewrite(os.path.join(folder, "answers", "AN.md"), "# Holds\n\nIt holds.\n")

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
        said, code = self.run_main("queue", "10", "BB")
        self.assertEqual((said, code), ("BB is not ready: AM still runs. Nothing queued.\n", 1))
        self.assertNotIn("queued", plans.mission("10", "BB"))
        said, code = self.run_main("queue", "10", "BA")
        self.assertEqual(code, 0)
        self.assertIn("BA queued at", said)


if __name__ == "__main__":
    unittest.main()
