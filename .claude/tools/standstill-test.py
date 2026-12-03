#!/usr/bin/env python3
"""Check whom the standstill bell tells and in which words, never a real seat."""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import standstill  # noqa: E402


def at(clock: str) -> float:
    """23 November 2026 at `clock`, on this Mac, in epoch seconds."""
    return standstill.epoch(f"2026-11-23T{clock}")


class Words(unittest.TestCase):
    # Guards: the bell typing its line into the wrong session's pane
    def test_a_standstill_tells_the_seat_above_then_the_driver(self):
        self.assertEqual(standstill.lines("standstill", "22", "20", at("15:11:23"), ["20", "06"]),
                         [("20", "My timer: session 22 waits on you since 15:11."),
                          ("06", "My timer: session 22 waits on session 20 since 15:11.")])

    def test_an_idle_drive_tells_its_owner(self):
        self.assertEqual(standstill.lines("idle", "99", "", at("21:04:21"), ["99"]),
                         [("99", "My timer: your whole drive sits idle since 21:04.")])

    # Guards: 28 November: session 18's deploy waited at its door from
    # 13:13 on a commit never pushed, and no line reached it.
    def test_a_late_run_tells_its_own_session_which_run_and_since_when(self):
        self.assertEqual(standstill.late_line("Deploy, try 2", standstill.epoch("2026-11-28T13:13:08"), ""),
                         "My timer: your run \"Deploy, try 2\" is late: it started at 13:13, and no usual time "
                         "is kept for it. Read its log now, and tell me what holds it.")
        self.assertEqual(standstill.late_line("Proof", standstill.epoch("2026-11-28T13:00:00"), "5 min"),
                         "My timer: your run \"Proof\" is late: it started at 13:00, and usually takes 5 min. "
                         "Read its log now, and tell me what holds it.")


def frozen(**changed) -> dict:
    """Sessions 99, 01 and 08 of 27 November, each turn ended by 21:04:21,
    each waiting on another, none running a command of its own."""
    sessions = {
        "99": {"ups": [], "closed": at("21:04:18"), "said": at("21:04:18"),
               "move": "Wait: session 08 builds its command. Session 01 then refreshes your set."},
        "01": {"ups": ["99"], "closed": at("21:04:09"), "said": at("21:04:09"),
               "move": "Wait: session 08 builds its command. I then refresh your set, and close it."},
        "08": {"ups": ["01", "99"], "closed": at("21:04:21"), "said": at("21:04:21"),
               "move": "Wait: your last step on the kept set comes next."}}
    for nn, more in changed.items():
        sessions[nn] = {**sessions[nn], **more}
    return sessions


class Idle(unittest.TestCase):
    # Guards: the incident of 27 November: sessions 99, 01 and 08 idle from 21:04 to 21:08, no bell.
    def test_tonights_frozen_drive_rings_three_minutes_on(self):
        self.assertEqual(standstill.stills(frozen(), at("21:08:00")), [])
        self.assertEqual(standstill.idles(frozen(), at("21:07:20")), [])
        self.assertEqual(standstill.idles(frozen(), at("21:07:21")), [("99", ["01", "99"], at("21:04:21"))])

    def test_a_drive_still_working_somewhere_is_never_idle(self):
        for changed in ({"08": {"behind": True}}, {"08": {"pending": True}}, {"01": {"busy": True}},
                        {"08": {"closed": 0.0}}, {"99": {"move": "Ruling: keep the plan."}}):
            with self.subTest(changed):
                self.assertEqual(standstill.idles(frozen(**changed), at("21:09:00")), [])


RULING = "Ruling: I run `/reaper 33`. P3's work is kept."
ASKED = ("My timer: the drive of session 03, 03-driver, sits idle since 02:45, and its top seat asks me: "
         f"\"{RULING}\"")


def night(clock: str) -> float:
    """3 December 2026 at `clock`, on this Mac, in epoch seconds."""
    return standstill.epoch(f"2026-12-03T{clock}")


def stood(**changed) -> dict:
    """Team 30's drive of 3 December, as the bell's picture held it: 03 asks me, and nothing runs."""
    sessions = {
        "03": {"ups": [], "title": "03-driver", "closed": night("02:45:49"), "move": RULING,
               "woke": {"06": night("00:16:00"), "30": night("02:45:00")}},
        "06": {"ups": ["03"], "closed": night("00:15:57"), "move": "Wait: session 03, my driver, checks this rework."},
        "30": {"ups": ["03"], "closed": night("02:44:44"), "woke": {"33": night("02:44:00")},
               "move": "Wait: session 05 gives seat 33's route, through session 03. Then P5 goes out."},
        "33": {"ups": ["30", "03"], "closed": night("02:43:30"), "move": "Wait: session 30 checks this mission."}}
    for nn, more in changed.items():
        sessions[nn] = {**sessions[nn], **more}
    return {nn: {**s, "said": min(s["closed"], night("02:43:30"))} for nn, s in sessions.items()}


class Bell(unittest.TestCase):
    """The bell on a made-up drive: what it typed, and what it buzzed."""

    def setUp(self):
        import page
        import panes
        import push
        import registry
        self.typed, self.buzzed, self.advisor = [], [], "01"
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        self.put("03", "autonomous-drive/drive.json", {"state": "running", "thinker": "05"})
        for what, name, fake in ((standstill, "STATE", folder.name),
                                 (registry, "folder", lambda nn: os.path.join(self.root, nn)),
                                 (standstill, "advisor", lambda drive: self.advisor if self.advisor not in drive else ""),
                                 (page, "typable", lambda nn, ok: ("", {}, nn)),
                                 (panes, "say", lambda pane, line: self.took(pane, line)),
                                 (push, "send", lambda *a: self.buzzed.append(a))):
            p = patch.object(what, name, fake, create=True)
            p.start()
            self.addCleanup(p.stop)
        self.takes = True

    def put(self, nn: str, name: str, kept: dict):
        """One made-up file in session NN's folder."""
        path = os.path.join(self.root, nn, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(kept, f)

    def took(self, pane, line):
        if self.takes:
            self.typed.append((pane, line))
        return self.takes


class Asked(Bell):
    def look(self, clock: str, sessions: dict) -> list:
        """What every pass of the bell typed at `clock`."""
        self.typed.clear()
        with patch.object(standstill, "picture", lambda: sessions):
            standstill.once({}, night(clock))
            if hasattr(standstill, "ask_once"):
                standstill.ask_once(night(clock))
        return list(self.typed)

    # Guards: 3 December: team 30 stood still from 02:44 to 09:14, its
    # driver asking `/reaper 33`, and no bell rang.
    def test_the_night_of_3_december_rings_my_advisor_three_minutes_on_then_each_thirty(self):
        self.assertEqual(self.look("02:48:48", stood()), [])
        self.assertEqual(self.look("02:48:49", stood()), [("01", ASKED)])
        self.assertEqual(self.look("02:49:49", stood()), [], "the same ask, a minute on")
        self.assertEqual(self.look("03:18:48", stood()), [])
        self.assertEqual(self.look("03:18:49", stood()), [("01", ASKED)])
        self.assertEqual(self.buzzed, [], "one line to my advisor, and no buzz")

    # Guards: on 3 December, at 10:24 and 10:54, the bell rang my advisor on a drive I had put on hold.
    def test_a_drive_i_put_on_hold_rings_nobody(self):
        asks_to_resume = stood(**{"03": {"move": "Ruling: resume the drive when you choose. Say 'Resume the drive.'"}})
        self.assertEqual(self.look("02:48:49", asks_to_resume), [])
        self.put("03", "autonomous-drive/drive.json", {"state": "paused", "thinker": "05", "at": "40"})
        self.assertEqual(self.look("02:48:49", stood()), [])
        idle = stood(**{"03": {"move": "Wait: your press of Launch."}})
        self.assertEqual(self.look("02:48:49", idle), [])

    # Guards: any other ask of a drive nobody holds still rings.
    def test_an_ask_that_is_no_hold_still_rings(self):
        self.assertEqual(self.look("02:48:49", stood()), [("01", ASKED)])

    # Guards: the driver's wait woke it each 50 minutes that night, and it
    # said the same move again: neither a new ask nor a new start.
    def test_the_same_ask_said_again_keeps_its_start_and_its_thirty_minutes(self):
        self.look("02:48:49", stood())
        self.look("02:57:30", stood())
        self.assertEqual(self.look("02:59:00", stood(**{"03": {"closed": 0.0, "busy": True}})), [])
        again = stood(**{"03": {"closed": night("02:59:04")}})
        for clock in ("03:02:30", "03:09:00", "03:16:00", "03:18:48"):
            self.assertEqual(self.look(clock, again), [])
        self.assertEqual(self.look("03:18:50", again), [("01", ASKED)])

    def test_a_new_ask_rings_anew_and_an_answered_one_never_again(self):
        self.look("02:48:49", stood())
        new = stood(**{"03": {"closed": night("02:52:00"), "move": "Answer: which seat goes first?"}})
        got = self.look("02:55:00", new)
        self.assertEqual([p for p, _ in got], ["01"])
        self.assertIn("since 02:52", got[0][1])
        self.assertIn("\"Answer: which seat goes first?\"", got[0][1])
        action = stood(**{"03": {"closed": night("02:55:00"), "move": "Action: press Launch on 1100."}})
        self.assertIn("\"Action: press Launch on 1100.\"", self.look("02:58:00", action)[0][1])
        self.assertEqual(self.look("03:40:00", stood(**{"03": {"closed": night("02:59:00"), "busy": True}})), [])

    def test_an_ask_standing_through_real_work_starts_again_after_it(self):
        self.look("02:48:49", stood())
        self.look("03:00:00", stood(**{"33": {"closed": 0.0, "busy": True}}))
        after = stood(**{"33": {"closed": night("03:20:00")}})
        self.assertEqual(self.look("03:22:00", after), [])
        self.assertIn("since 03:20", self.look("03:23:00", after)[0][1])

    def test_a_drive_with_work_running_rings_nobody(self):
        for changed in ({"33": {"behind": True}}, {"33": {"pending": True}}, {"30": {"busy": True}},
                        {"33": {"closed": 0.0}}, {"03": {"behind": True}}):
            with self.subTest(changed):
                self.assertEqual(self.look("06:00:00", stood(**changed)), [])

    def test_a_session_of_mine_i_drive_in_chat_rings_nobody(self):
        alone = {"08": {"ups": [], "closed": night("02:00:00"), "said": 0.0, "move": RULING}}
        self.assertEqual(self.look("06:00:00", alone), [])
        topic = {"05": {"ups": [], "closed": night("02:00:00"), "said": 0.0, "move": RULING},
                 "08": {"ups": ["05"], "partial": True, "closed": night("02:00:00"), "said": 0.0, "move": RULING}}
        self.assertEqual(self.look("06:00:00", topic), [], "08 is driven on one topic alone")

    # Guards: my advisor rung for a thinker of mine that drives its helpers
    def test_a_thinker_driving_its_helpers_rings_nobody(self):
        helped = {"05": {"ups": [], "title": "05-thinker", "closed": night("02:00:00"), "said": 0.0, "move": RULING},
                  "08": {"ups": ["05"], "closed": night("02:00:00"), "said": 0.0, "move": "Done: the part is cut."}}
        self.assertEqual(self.look("06:00:00", helped), [])
        self.put("05", "teams.json", {"teams": [{"seat": "30"}]})
        self.put("05", "stages.json", {"stages": [{"name": "Stage A", "missions": []}]})
        self.put("05", "autonomous-drive/drive.json", {"state": "running"})
        self.assertEqual(self.look("06:30:00", helped), [], "the plans a thinker writes make it neither")

    def test_a_teams_lead_at_the_top_rings_my_advisor(self):
        led = {"40": {"ups": [], "title": "40-lead", "closed": night("02:00:00"), "said": 0.0, "move": RULING},
               "41": {"ups": ["40"], "closed": night("02:00:00"), "said": 0.0, "move": "Done: mission 01."}}
        self.assertEqual(self.look("05:00:00", led), [], "it holds no plan")
        self.put("40", "stages.json", {"stages": [{"name": "Stage A", "missions": []}]})
        self.assertEqual([p for p, _ in self.look("06:00:00", led)], ["01"])

    def test_no_advisor_up_or_one_at_the_top_itself_rings_nobody(self):
        self.advisor = "03"
        self.assertEqual(self.look("06:00:00", stood()), [])
        self.advisor = ""
        self.assertEqual(self.look("06:00:00", stood()), [])

    def test_a_line_iterm_never_took_is_tried_again(self):
        self.takes = False
        self.assertEqual(self.look("02:48:49", stood()), [])
        self.takes = True
        self.assertEqual(self.look("02:49:49", stood()), [("01", ASKED)])

    def test_a_wait_at_the_top_rings_as_before(self):
        wait = stood(**{"03": {"move": "Wait: session 30 reports."}})
        self.assertEqual(self.look("02:48:49", wait), [("03", "My timer: your whole drive sits idle since 02:45.")])

    # Guards: my phone buzzing in the same minute the bell told the owner.
    def test_my_phone_buzzes_ten_minutes_after_the_owner_and_once(self):
        wait, rung = stood(**{"03": {"move": "Wait: session 30 reports."}}), {}
        with patch.object(standstill, "picture", lambda: wait):
            for clock in ("02:48:49", "02:58:48"):
                standstill.once(rung, night(clock))
                self.assertEqual(self.buzzed, [])
            for clock in ("02:58:49", "03:30:00"):
                standstill.once(rung, night(clock))
        self.assertEqual(self.buzzed, [("A drive stands still", "Session 03's whole drive sits idle since 02:45.", "/")])
        self.assertEqual([p for p, _ in self.typed], ["03"])


def asked(**changed) -> dict:
    """16:49 of 3 December: mission 45 asks its lead 40, which never woke on it. 01 owns the drive."""
    sessions = {
        "01": {"ups": [], "closed": night("16:45:00"), "said": night("16:45:00"), "woke": {}, "move": "Wait: team 40 builds."},
        "40": {"ups": ["01"], "closed": night("16:30:43"), "said": night("16:30:43"), "woke": {"45": night("16:17:17")},
               "move": "Wait: session 45 finishes."},
        "45": {"ups": ["40", "01"], "closed": night("16:49:02"), "said": night("16:49:02"), "woke": {},
               "move": "Ruling: grant line 7 of that file."}}
    for nn, more in changed.items():
        sessions[nn] = {**sessions[nn], **more}
    return sessions


class Stall(Bell):
    """Each ask unanswered, and each slow run: its seat, then its owner, then my phone."""

    def setUp(self):
        super().setUp()
        import page
        self.runs, self.rung = [], {}
        tab = type("Tab", (), {"slow_runs": lambda _, now, limit: list(self.runs)})()
        for what, name, fake in ((page, "tool", lambda name: tab),):
            p = patch.object(what, name, fake)
            p.start()
            self.addCleanup(p.stop)

    def look(self, clock: str, sessions: dict) -> list:
        self.typed.clear()
        with patch.object(standstill, "picture", lambda: sessions):
            standstill.stall_once(self.rung, night(clock))
        return list(self.typed)

    # Guards: 3 December, 16:49: session 45's ask stood unread, and I found it at 16:52.
    def test_an_ask_tells_its_seat_then_its_owner_then_my_phone(self):
        self.assertEqual(self.look("16:52:01", asked()), [])
        self.assertEqual(self.look("16:52:02", asked()),
                         [("40", 'My timer: session 45 asks you since 16:49, unanswered: "Ruling: grant line 7 of that file."')])
        self.assertEqual(self.look("16:55:01", asked()), [])
        self.assertEqual(self.look("16:55:02", asked()),
                         [("01", 'My timer: session 45 asks session 40 since 16:49, unanswered: '
                                 '"Ruling: grant line 7 of that file."')])
        self.look("17:05:01", asked())
        self.assertEqual(self.buzzed, [])
        self.look("17:05:02", asked())
        self.look("17:30:00", asked())
        self.assertEqual(len(self.buzzed), 1)

    def test_an_answered_ask_is_forgotten_and_a_new_one_rings_anew(self):
        self.look("16:52:02", asked())
        self.assertEqual(self.look("16:56:00", asked(**{"45": {"closed": 0.0}})), [])
        self.assertEqual(self.rung, {})
        later = asked(**{"45": {"closed": night("16:57:00"), "said": night("16:57:00")}})
        self.assertEqual([p for p, _ in self.look("17:00:00", later)], ["40"])

    def test_a_seat_at_work_on_it_a_carried_ask_a_topic_a_stop_and_a_hold_ring_nobody(self):
        for changed in ({"40": {"closed": 0.0, "woke": {"45": night("16:49:05")}}},
                        {"40": {"closed": night("16:50:00"), "move": "Ruling: which file?"}},
                        {"45": {"partial": True}}, {"45": {"move": "Wait: session 40 checks."}},
                        {"45": {"move": "Action: stop this session. Type `/9-session-stop`."}},
                        {"45": {"move": "Ruling: resume the drive when you choose."}}):
            with self.subTest(changed):
                self.rung.clear()
                got = self.look("17:20:00", asked(**changed))
                self.assertEqual([line for line in got if "session 45" in line[1]], [])

    # Guards: a lead mid-turn on other work hiding an ask it never woke on.
    def test_a_lead_busy_on_something_else_is_still_told(self):
        busy = asked(**{"40": {"closed": 0.0}})
        self.assertEqual([p for p, _ in self.look("16:53:00", busy)], ["40"])

    # Guards: 3 December, 16:53: one run of 59 files, near half an hour, with nothing to say so.
    def test_a_missions_slow_run_tells_it_and_its_lead_then_the_owner(self):
        self.put("40", "stages.json", {"stages": [{"name": "Stage A", "missions": []}]})
        busy = asked(**{"45": {"closed": 0.0, "busy": True}})
        self.runs = [("45", "59 test files", night("16:53:00"))]
        got = self.look("16:58:01", busy)
        self.assertEqual([p for p, _ in got], ["45", "40"])
        self.assertIn('your run "59 test files" runs since 16:53, past five minutes', got[0][1])
        self.assertIn("Say go on, or cut it.", got[1][1])
        self.assertEqual(self.look("17:01:00", busy), [])
        self.assertEqual([p for p, _ in self.look("17:01:01", busy)], ["01"])

    def test_a_run_of_no_mission_of_a_lead_rings_nobody(self):
        busy = asked(**{"45": {"closed": 0.0, "busy": True}})
        for nn in ("45", "40", "01", "77"):
            self.runs = [(nn, "59 test files", night("16:53:00"))]
            self.assertEqual(self.look("17:10:00", busy), [], "45's lead holds no plan, and no other is a mission")

    def test_a_drive_i_put_on_hold_stays_silent(self):
        self.put("01", "autonomous-drive/drive.json", {"state": "paused", "thinker": "05", "at": "40"})
        self.assertEqual(self.look("16:53:00", asked()), [])


class Advisor(unittest.TestCase):
    def found(self, held: dict, live: tuple, drive: set) -> str:
        import follow
        import registry
        with tempfile.TemporaryDirectory() as root:
            for nn, (_, listed) in held.items():
                os.mkdir(os.path.join(root, nn))
                if listed is not None:
                    with open(os.path.join(root, nn, "advising.json"), "w") as f:
                        json.dump({n: {"session": "s" + n} for n in listed}, f)
            records = {nn: {"title": title, "session_id": "s" + nn} for nn, (title, _) in held.items()}
            with patch.object(registry, "entries", lambda: records), \
                    patch.object(registry, "folder", lambda nn: os.path.join(root, nn)), \
                    patch.object(registry, "claude_records", lambda fresh=False: {"s" + n: {} for n in live}), \
                    patch.object(follow, "copied", lambda nn: set()):
                return standstill.advisor(drive)

    def test_the_seat_holding_the_list_is_the_one_that_lists_the_drive_else_the_first(self):
        held = {"01": ("01-advisor", ["08"]), "02": ("02-advisor", ["03"]), "03": ("03-driver", None),
                "04": ("04-x-second-advisor", ["03"])}
        self.assertEqual(self.found(held, ("01", "02", "03", "04"), {"03"}), "02")
        self.assertEqual(self.found(held, ("01", "03", "04"), {"03"}), "01")
        self.assertEqual(self.found(held, ("03", "04"), {"03"}), "", "a second advisor never counts")
        self.assertEqual(self.found(held, ("01", "02"), {"01", "02"}), "", "never a seat of the drive itself")


if __name__ == "__main__":
    unittest.main()
