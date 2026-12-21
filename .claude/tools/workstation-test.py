#!/usr/bin/env python3
"""Check which ended turns light 1100's white dot, and its strip's order, on made-up sessions."""

import importlib.util
import json
import os
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("workstation_tool_test", os.path.join(HERE, "workstation.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def lit(moves: dict, ended: dict = None, log: str = "", on: dict = None, armed: tuple = ()) -> tuple:
    """lights() over made-up red sessions: each one's move, its turn's end, the stall alarm's log, whom each waits on, and whose wait runs."""
    held = {nn: {"transcript": nn} for nn in moves}
    sessions = {nn: {"colour": "red"} for nn in moves}
    with tempfile.TemporaryDirectory() as state:
        with open(os.path.join(state, tool.stall_alarm.LOG), "w") as f:
            f.write(log)
        with patch.object(tool.stall_alarm, "STATE", state), \
                patch.object(tool.transcripts, "last_said", lambda p: ("", {}, moves[p])), \
                patch.object(tool.transcripts, "closed_at", lambda p: (ended or {}).get(p, "2026-11-29T13:00:00")), \
                patch.object(tool.page.awaited, "LAST", on or {}), \
                patch.object(tool.wake, "waiting", lambda rec, mine: mine["transcript"] in armed):
            return tool.lights(held, sessions, {})


class Lights(unittest.TestCase):
    # Guards: a move asking me here lights; an action elsewhere, a plain wait (a red
    # push) or a wait on a working session lights nothing.
    def test_only_a_move_asking_me_here_lights(self):
        for move in ("Ruling: agree item 19, on my page.", "Answer: say yes, or correct an item.",
                     "Action: stop this session. Type `/9-stop`."):
            self.assertEqual(lit({"05": move}), ({"05"}, set()), move)
        for move in ("Action: send my verdicts on session 20's wave 1.", "Action: press Launch on 1100.",
                     "Action: type `/session-resume 06` in session 02."):
            self.assertEqual(lit({"05": move}), (set(), set()), move)
        got = lit({"20": "Wait: GitHub's checks finish near 13:14. Their result types here."})
        self.assertEqual(got, (set(), set()), "session 20's red push, 29 November")
        self.assertEqual(lit({"06": "Wait: team 20 builds S6, and session 08 reports next."}), (set(), set()))

    # Guards: a ring of waits naming each other, two or three, lights each in it, unless a wait of
    # theirs still runs; the stall alarm lights until the session moves; a late run lights nothing.
    def test_a_ring_or_the_stall_alarm_lights_until_its_sessions_move(self):
        two = {"01": "Wait: session 02 speaks next.", "02": "Wait: session 01 answers my report."}
        self.assertEqual(lit(two), (set(), {"01", "02"}))
        on = {"01": ["02"], "02": ["01"]}
        self.assertEqual(lit(two, on=on), (set(), {"01", "02"}))
        self.assertEqual(lit(two, on=on, armed=("01",)), (set(), set()))
        got = lit({"99": "Wait: session 01 rules it.", "01": "Wait: session 08 reports.",
                   "08": "Wait: session 99 checks.", "04": "Wait: session 99 checks."})
        self.assertEqual(got[1], {"99", "01", "08"}, "04 waits into the ring, but is not in it")
        log = "2026-11-29T13:09:21 hang of 22 since 13:05: told 20, 06\n"
        moves = {"22": "Wait: session 20 checks B2.", "20": "Wait: GitHub's checks."}
        self.assertEqual(lit(moves, log=log)[1], {"20", "22"})
        moved = {"22": "2026-11-29T13:10:00", "20": "2026-11-29T13:10:00"}
        self.assertEqual(lit(moves, ended=moved, log=log)[1], set(), "both moved after the ring")
        # A question told to me lights the session asking it. One told to its driver lights neither.
        asks = {"04": "Action: send your feedback on the map, on your Prototype tab.", "02": "Wait: session 07 lands."}
        told = "2026-11-29T13:09:21 asked of 04 since 12:54: told {}\n"
        self.assertEqual(lit(asks, log=told.format("me")), (set(), {"04"}))
        self.assertEqual(lit(asks, ended={"04": "2026-11-29T13:10:00"}, log=told.format("me")), (set(), set()))
        self.assertEqual(lit(asks, log=told.format("02")), (set(), set()))
        log = "2026-11-29T13:55:02 late Proof of 18, started 13:54: told 18\n"
        self.assertEqual(lit({"18": "Wait: my proof ends near 13:57."}, log=log), (set(), set()))


class Rail(unittest.TestCase):
    # Guards: a session waiting on another reads red, one whose run waits in the line green, and neither's page
    # wears the dot: a page waits on me beside a session that waits on me.
    def test_a_wait_on_another_reads_red_and_a_run_in_line_green_with_no_dot(self):
        held = {nn: {"number": nn, "title": f"{nn}-work", "session_id": f"s{nn}"} for nn in ("05", "06", "07")}
        live = {f"s{nn}": {"pid": 1, "status": "idle"} for nn in held}
        with patch.object(tool.registry, "entries", lambda: held), \
                patch.object(tool.registry, "claude_records", lambda: live), \
                patch.object(tool.panes, "ids", lambda *_: None), \
                patch.object(tool.wake, "launched", lambda *_: False), \
                patch.object(tool.wake, "pushed", lambda *_: False), \
                patch.object(tool.wake, "waiting", lambda *_: True), \
                patch.object(tool.page.awaited, "works", lambda *_: False), \
                patch.object(tool.page.awaited, "sessions", lambda rec, mine: ["07"] if mine["number"] == "05" else []), \
                patch.object(tool.in_line, "waits", lambda rec, mine: {"before": 1} if mine["number"] == "06" else {}), \
                patch.object(tool.launcher, "read", lambda nn: [{"name": "a row"}]), \
                patch.object(tool.launcher, "scheduled", lambda nn: False):
            got = tool.model()
        self.assertEqual({nn: s["colour"] for nn, s in got["sessions"].items()}, {"05": "red", "06": "green", "07": "red"})
        self.assertEqual([k for k, p in got["pages"].items() if p["waits"]], ["launch:07"])


# Home's own lines drawing the strip, on team 30 and its member 31, with the advisors stdin names.
# Each group, chip and tab draws its name alone.
STRIP = r"""
const atop = JSON.parse(require('fs').readFileSync(0, 'utf8')), box = {}, id = '30', ov = 'plan:30';
const tabs = [...atop, '30', '31'], hub = {overview: ov, advisors: atop, tabs};
const M = {pages: Object.fromEntries(tabs.map(nn => [nn, {nn}])), hubs: {'30': hub}};
const pane = 'overview', right = '30', $ = () => box, tabsOf = h => h.tabs, hidden = () => false;
const oneAtATime = () => true, group = (_, nn) => nn + ' ', chip = nn => nn, tab = k => (k === ov ? 'team' : k) + ' ';
"""


class Strip(unittest.TestCase):
    def order(self, advisors: list) -> list:
        """The strip as it reads, left to right."""
        draw = re.search(r"  const ts = tabsOf\(hub\).*?(?=  if \(ov\) \{)", tool.around("{}", "", ""), re.S).group(0)
        ran = subprocess.run(["node", "-e", STRIP + draw + "console.log(box.innerHTML);"],
                             input=json.dumps(advisors), capture_output=True, text=True)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        return ran.stdout.split()

    # Guards: the strip put a team's tab before its advisor's, against the rail.
    def test_an_advisors_tabs_come_before_the_team_it_advises(self):
        self.assertEqual(self.order(["01"]), ["01", "team", "30", "31"])
        self.assertEqual(self.order(["01", "02"]), ["01", "02", "team", "30", "31"])
        self.assertEqual(self.order([]), ["team", "30", "31"])


if __name__ == "__main__":
    unittest.main()
