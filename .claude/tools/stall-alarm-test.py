#!/usr/bin/env python3
"""Check whom the stall alarm tells, in which words, and that each stall tells once, never a real seat."""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import stall_alarm  # noqa: E402
import unfinished  # noqa: E402


def at(clock: str, day: str = "2026-11-23") -> float:
    """DAY at `clock`, on this Mac, in epoch seconds."""
    return stall_alarm.epoch(f"{day}T{clock}")


def night(clock: str) -> float:
    return at(clock, "2026-12-03")


def fresh(test: unittest.TestCase) -> None:
    """A new made-up drive for TEST, as its setUp builds it."""
    test.doCleanups()
    test.setUp()


class Words(unittest.TestCase):
    # Guards: the alarm typing its line into the wrong session's pane, or under a name nobody knows.
    def test_each_line_opens_with_the_alarm_and_its_case(self):
        self.assertEqual(stall_alarm.lines("standstill", "22", "20", at("15:11:23"), ["20", "06"]),
                         [("20", "Stall alarm: Waiting on each other. Session 22 waits on you since 15:11."),
                          ("06", "Stall alarm: Waiting on each other. Session 22 waits on session 20 since 15:11.")])
        self.assertEqual(stall_alarm.lines("idle", "99", "", at("21:04:21"), ["99"]),
                         [("99", "Stall alarm: Whole drive idle. Your whole drive sits idle since 21:04.")])
        self.assertEqual(stall_alarm.lines("forgotten", "22", "20", at("15:11:23"), ["20"]),
                         [("20", "Stall alarm: Session forgotten. Session 22 sits idle since 15:11, "
                                 "and you sent it nothing.")])
        self.assertEqual(stall_alarm.late_line("Deploy, try 2", at("13:13:08", "2026-11-28"), ""),
                         "Stall alarm: Run overdue. Your run \"Deploy, try 2\" is late: it started at 13:13, and no "
                         "usual time is kept for it. Read its log now, and tell me what holds it.")
        self.assertEqual(set(stall_alarm.CASES.values()), {
            "Waiting on each other", "Frozen mid-turn", "Whole drive idle", "Drive waits on you", "Run overdue",
            "Question unread", "Test run too slow", "Session forgotten", "Seat idle",
            "No objective finished", "An hour in"})

    # Guards: a turn the alarm's own line opened counted as work, so each stall looked new.
    def test_a_turn_the_alarm_opened_is_no_work(self):
        def said(clock, words):
            return {"type": "user", "timestamp": f"2026-12-07T{clock}.000Z", "message": {"content": words}}
        tail = [said("19:00:00", "Fix the rail."), {"type": "assistant", "timestamp": "2026-12-07T19:01:00.000Z"},
                said("19:30:00", "Stall alarm: Whole drive idle. Your whole drive sits idle since 14:22."),
                said("19:40:00", "My timer: your whole drive sits idle since 14:26.")]
        import transcripts
        self.assertEqual(stall_alarm.worked(tail), stall_alarm.epoch(transcripts.stamp(tail[0])))
        self.assertEqual(stall_alarm.worked(tail[2:]), stall_alarm.epoch(transcripts.stamp(tail[2])))
        self.assertEqual(stall_alarm.worked([]), 0.0)


class Bell(unittest.TestCase):
    """The alarm on a made-up drive: what it typed, and to whom."""

    def setUp(self):
        import page
        import panes
        import registry
        self.typed, self.advisor = [], "01"
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        # When I last typed into each session, by number.
        self.runs, self.late, self.mine = [], [], {}
        tab = type("Tab", (), {"slow_runs": lambda _, now, limit: list(self.runs),
                               "late_runs": lambda _, now: list(self.late), "human": lambda _, s: s,
                               "late_at": lambda _, since, usual: since + 600})()
        for what, name, fake in ((stall_alarm, "STATE", folder.name), (unfinished, "STATE", folder.name),
                                 (registry, "folder", lambda nn: os.path.join(self.root, nn)),
                                 (stall_alarm, "advisor", lambda drive: self.advisor if self.advisor not in drive else ""),
                                 (page, "typable", lambda nn, ok: ("", {}, nn)),
                                 (page, "tool", lambda name: tab),
                                 (stall_alarm, "my_last", lambda nn, since: at_ if (at_ := self.mine.get(nn, 0)) >= since else 0),
                                 (panes, "say", lambda pane, line: self.took(pane, line))):
            p = patch.object(what, name, fake)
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

    def look(self, now: float, sessions: dict, rung: dict) -> list:
        """What one pass of every case typed, at NOW, as watch() runs them: RUNG keeps what each pass told."""
        self.typed.clear()
        with patch.object(stall_alarm, "picture", lambda: sessions):
            stall_alarm.once(rung.setdefault("once", {}), now)
            stall_alarm.late_once(rung.setdefault("late", set()), now)
            stall_alarm.ask_once(now)
            stall_alarm.stall_once(rung.setdefault("stalls", {}), now)
            stall_alarm.seat_once(rung.setdefault("seats", {}), now)
        return list(self.typed)


def waiting(**changed) -> dict:
    """A mission waits on its lead, whose wait never woke on it; a third seat owns the drive."""
    sessions = {
        "06": {"ups": [], "closed": at("15:00:00"), "said": at("15:00:00"), "move": "Wait: team 20 builds.",
               "busy": True},
        "20": {"ups": ["06"], "closed": at("15:10:03"), "said": at("15:10:03"), "move": "Wait: session 22 builds B2."},
        "22": {"ups": ["20", "06"], "closed": at("15:11:23"), "said": at("15:11:23"),
               "move": "Wait: session 20, my team's lead, checks B2.", "worked": at("15:05:00")}}
    for nn, more in changed.items():
        sessions[nn] = {**sessions[nn], **more}
    return sessions


class Cases(Bell):
    # Guards: two sessions waiting on each other, nobody told.
    def test_waiting_on_each_other_tells_each_seat_above_once(self):
        rung = {}
        self.assertEqual(self.look(at("15:14:22"), waiting(), rung), [])
        self.assertEqual(self.look(at("15:14:23"), waiting(), rung), [
            ("20", "Stall alarm: Waiting on each other. Session 22 waits on you since 15:11."),
            ("06", "Stall alarm: Waiting on each other. Session 22 waits on session 20 since 15:11.")])
        self.assertEqual(self.look(at("15:30:00"), waiting(), rung), [], "told once")
        # A session starting work ends the silence: a stall after it is told again.
        again = waiting(**{"22": {"closed": at("15:40:00"), "said": at("15:40:00"), "worked": at("15:35:00")}})
        self.assertEqual(len(self.look(at("15:43:00"), again, rung)), 2)

    # Guards: a session frozen mid-turn, silent, nobody told.
    def test_frozen_mid_turn_tells_each_seat_above_once(self):
        rung = {}
        frozen = waiting(**{"22": {"closed": 0.0, "busy": True, "grew": at("15:00:00")}})
        self.assertEqual(self.look(at("15:09:59"), frozen, rung), [])
        got = self.look(at("15:10:00"), frozen, rung)
        self.assertEqual([p for p, _ in got], ["20", "06"])
        self.assertTrue(all(line.startswith("Stall alarm: Frozen mid-turn. Session 22 is silent since 15:00")
                            for _, line in got))
        self.assertEqual(self.look(at("15:30:00"), frozen, rung), [])

    # Guards: a whole drive's sessions idle for minutes, no line.
    def test_a_whole_drive_idle_tells_its_owner_once(self):
        idle = {
            "99": {"ups": [], "closed": at("21:04:18", "2026-11-27"), "said": at("21:04:18", "2026-11-27"),
                   "move": "Wait: session 08 builds its command. Session 01 then refreshes your set."},
            "01": {"ups": ["99"], "closed": at("21:04:09", "2026-11-27"), "said": at("21:04:09", "2026-11-27"),
                   "move": "Wait: session 08 builds its command. I then refresh your set, and close it."},
            "08": {"ups": ["01", "99"], "closed": at("21:04:21", "2026-11-27"), "said": at("21:04:21", "2026-11-27"),
                   "move": "Wait: your last step on the kept set comes next."}}
        rung = {}
        self.assertEqual(self.look(at("21:07:20", "2026-11-27"), idle, rung), [])
        self.assertEqual(self.look(at("21:07:21", "2026-11-27"), idle, rung),
                         [("99", "Stall alarm: Whole drive idle. Your whole drive sits idle since 21:04.")])
        self.assertEqual(self.look(at("21:30:00", "2026-11-27"), idle, rung), [])

    # Guards: a team stood still for hours, its driver asking `/reaper 33`, nobody heard,
    # and then my advisor reminded each 30 minutes.
    def test_a_drive_waiting_on_me_tells_my_advisor_once_until_a_session_works(self):
        self.put("03", "drive/drive.json", {"state": "running", "thinker": "05"})
        ruling = "Ruling: I run `/reaper 33`. P3's work is kept."

        def stood(**changed):
            sessions = {
                "03": {"ups": [], "title": "03-driver", "closed": night("02:45:49"), "move": ruling,
                       "woke": {"30": night("02:45:00")}, "worked": night("02:40:00")},
                "30": {"ups": ["03"], "closed": night("02:44:44"), "woke": {"33": night("02:44:00")},
                       "move": "Wait: session 05 gives seat 33's route, through session 03."},
                "33": {"ups": ["30", "03"], "closed": night("02:43:30"), "move": "Wait: session 30 checks this mission."}}
            for nn, more in changed.items():
                sessions[nn] = {**sessions[nn], **more}
            return {nn: {**s, "said": min(s["closed"], night("02:43:30"))} for nn, s in sessions.items()}
        rung = {}
        self.assertEqual(self.look(night("02:48:48"), stood(), rung), [])
        got = self.look(night("02:48:49"), stood(), rung)
        self.assertEqual(got, [("01", 'Stall alarm: Drive waits on you. The drive of session 03, 03-driver, sits '
                                      f'idle since 02:45, and its top seat asks me: "{ruling}"')])
        for clock in ("03:18:49", "05:00:00", "09:14:00"):
            self.assertEqual(self.look(night(clock), stood(), rung), [], f"silent at {clock}")
        # A session of the drive works, and the drive stands idle again: told anew.
        after = stood(**{"33": {"closed": night("09:20:00"), "worked": night("09:15:00")}})
        self.assertEqual([p for p, _ in self.look(night("09:23:00"), after, rung)], ["01"])
        # A hold of mine tells nobody.
        fresh(self)
        self.put("03", "drive/drive.json", {"state": "paused", "thinker": "05", "at": "40"})
        self.assertEqual(self.look(night("02:48:49"), stood(), {}), [])

    # Guards: a deploy waited at its door on a commit never pushed.
    def test_a_run_overdue_tells_its_own_session_once(self):
        self.late = [("18", "Deploy, try 2", at("13:13:08", "2026-11-28"), "")]
        rung = {}
        self.assertEqual([p for p, _ in self.look(at("13:40:00", "2026-11-28"), {}, rung)], ["18"])
        self.assertEqual(self.look(at("13:50:00", "2026-11-28"), {}, rung), [])

    # Guards: a mission's "Ruling: grant line 7" stood unread, its lead's wait never woke.
    def test_a_question_unread_tells_its_seat_then_its_owner_each_once(self):
        def asked():
            return {"01": {"ups": [], "closed": night("16:45:00"), "said": night("16:45:00"), "woke": {},
                           "move": "Wait: team 40 builds.", "busy": True},
                    "40": {"ups": ["01"], "closed": night("16:30:43"), "said": night("16:30:43"),
                           "woke": {"45": night("16:17:17")}, "move": "Wait: session 45 finishes."},
                    "45": {"ups": ["40", "01"], "closed": night("16:49:02"), "said": night("16:49:02"), "woke": {},
                           "move": "Ruling: grant line 7 of that file."}}
        rung = {}
        self.assertEqual(self.look(night("16:52:01"), asked(), rung), [])
        self.assertEqual(self.look(night("16:52:02"), asked(), rung), [
            ("40", 'Stall alarm: Question unread. Session 45 asks you since 16:49, unanswered: '
                   '"Ruling: grant line 7 of that file."')])
        self.assertEqual(self.look(night("16:55:01"), asked(), rung), [])
        self.assertEqual([p for p, _ in self.look(night("16:55:02"), asked(), rung)], ["01"])
        for clock in ("17:05:02", "17:30:00", "19:00:00"):
            self.assertEqual(self.look(night(clock), asked(), rung), [], f"silent at {clock}")

    # Guards: one run of 59 files, near half an hour, with nothing to say so.
    def test_a_test_run_too_slow_tells_the_mission_and_its_lead_then_the_owner(self):
        self.put("40", "stages.json", {"stages": [{"name": "Stage A", "missions": []}]})
        busy = {"01": {"ups": [], "closed": 0.0, "busy": True},
                "40": {"ups": ["01"], "closed": 0.0, "busy": True},
                "45": {"ups": ["40", "01"], "closed": 0.0, "busy": True}}
        self.runs = [("45", "59 test files", night("16:53:00"), 5 * 60)]
        rung = {}
        got = self.look(night("16:58:01"), busy, rung)
        self.assertEqual([p for p, _ in got], ["45", "40"])
        self.assertTrue(got[0][1].startswith('Stall alarm: Test run too slow. Your run "59 test files" runs since 16:53'))
        self.assertEqual(self.look(night("17:01:00"), busy, rung), [])
        self.assertEqual([p for p, _ in self.look(night("17:01:01"), busy, rung)], ["01"])
        self.assertEqual(self.look(night("17:30:00"), busy, rung), [])
        # A walk past its own usual time is told as a walk, with that time, never as a test run.
        self.runs = [("45", "Walk · session 45", night("16:53:00"), 15 * 60)]
        got = self.look(night("17:08:01"), busy, {})
        self.assertIn('Your run "Walk · session 45" runs since 16:53, past 15 minutes. Let it go on', got[0][1])
        self.assertNotIn("Cut it", got[0][1])

    # Guards: a driven session left idle by its driver, its driver woken only at 15 and 60 minutes.
    def test_a_session_forgotten_tells_its_driver_once_at_three_minutes(self):
        def left(**changed):
            sessions = {"20": {"ups": [], "closed": 0.0, "busy": True, "woke": {"22": at("15:11:30")}},
                        "22": {"ups": ["20"], "closed": at("15:11:23"), "said": at("15:11:23"),
                               "move": "Wait: session 20, my team's lead, checks B2.", "worked": at("15:00:00")}}
            for nn, more in changed.items():
                sessions[nn] = {**sessions[nn], **more}
            return sessions
        rung = {}
        self.assertEqual(self.look(at("15:14:22"), left(), rung), [])
        self.assertEqual(self.look(at("15:14:23"), left(), rung), [
            ("20", "Stall alarm: Session forgotten. Session 22 sits idle since 15:11, and you sent it nothing.")])
        for clock in ("15:26:23", "16:11:23", "17:00:00"):
            self.assertEqual(self.look(at(clock), left(), rung), [], f"silent at {clock}")
        # Never one its driver has not read, one asking, or one driven on a topic alone.
        for changed in ({"20": {"woke": {}}}, {"22": {"move": "Ruling: keep B2."}}, {"22": {"partial": True}},
                        {"22": {"behind": True}}):
            with self.subTest(changed):
                got = self.look(at("15:20:00"), left(**changed), {})
                self.assertFalse([line for _, line in got if "Session forgotten" in line])

    # Guards: 27 lines typed into a lead on its sessions, kept open for my
    # walk, with nothing to turn the alarm off.
    def test_sessions_turned_off_ring_nothing_until_turned_on(self):
        import registry
        day = "2026-12-12"
        ends = {"11": "15:54:19", "12": "15:50:45", "13": "15:51:25", "14": "15:53:49", "15": "15:58:37"}

        def drive(worked):
            return {"10": {"ups": [], "closed": 0.0, "busy": True, "worked": worked,
                           "woke": {nn: at("15:59:00", day) for nn in ends}},
                    **{nn: {"ups": ["10"], "closed": at(end, day), "said": at(end, day),
                            "move": "Wait: session 10, my team's lead, checks it.", "worked": at("15:46:00", day)}
                       for nn, end in ends.items()}}
        held = {nn: {"title": nn, "session_id": f"s{nn}"} for nn in ("10", *ends)}
        with patch.object(registry, "entries", lambda: held):
            self.assertEqual(len(self.look(at("16:04:00", day), drive(0), {})), 5)
            stall_alarm.turn_off(list(ends))
            rung = {}
            for minute in range(4, 34):
                now = at(f"16:{minute:02d}:00", day)
                self.assertEqual(self.look(now, drive(now), rung), [], f"silent at 16:{minute:02d}")
            self.late = [("15", "Proof", at("15:00:00", day), "")]
            self.assertEqual(self.look(at("16:34:00", day), drive(0), {}), [], "its late run too")
            self.late = []
            still = drive(0)
            still["10"] = {**still["10"], "closed": at("16:00:00", day), "busy": False, "move": "Wait: session 11 ends."}
            self.assertEqual(self.look(at("16:34:00", day), still, {}), [], "nor the whole drive")
            stall_alarm.turn_on(["12"])
            self.assertEqual([line.split(" sits")[0] for _, line in self.look(at("16:35:00", day), drive(0), {})],
                             ["Stall alarm: Session forgotten. Session 12"])
            # Another session taking number 11 starts with its alarm on.
            held["11"] = {"title": "11-new", "session_id": "another"}
            self.assertEqual(len(self.look(at("16:36:00", day), drive(0), {})), 2)
            stall_alarm.turn_off([])
            self.assertEqual(self.look(at("16:37:00", day), drive(0), {}), [], "every session off")
            stall_alarm.turn_on([])
            self.assertEqual(len(self.look(at("16:38:00", day), drive(0), {})), 5)

    # Guards: the alarm typed into a lead while I worked with its team myself.
    def test_a_team_i_work_with_rings_only_fifteen_minutes_after_my_last_line(self):
        def left():
            return {"20": {"ups": [], "closed": 0.0, "busy": True, "woke": {"22": at("15:11:30")}},
                    "22": {"ups": ["20"], "closed": at("15:11:23"), "said": at("15:11:23"),
                           "move": "Wait: session 20, my team's lead, checks B2."},
                    "23": {"ups": ["20"], "closed": 0.0, "busy": True, "grew": at("15:24:00")}}
        for typed_in in ("20", "22", "23"):
            with self.subTest(typed_in=typed_in):
                self.mine, rung = {typed_in: at("15:10:00")}, {}
                self.late = [("23", "Proof", at("14:00:00"), "")]
                self.assertEqual(self.look(at("15:25:00"), left(), rung), [], "I work with the team")
                # What the Info panel says is coming is what then rings, and once rung, nothing is.
                self.assertEqual(stall_alarm.coming(left(), at("15:20:00"), {}),
                                 [{"at": at("15:25:00"), "about": ["22"], "to": ["20"]},
                                  {"at": at("15:25:00"), "about": ["23"], "to": ["23"]}])
                got = self.look(at("15:25:01"), left(), rung)
                self.assertEqual([p for p, _ in got], ["20", "23"], "fifteen minutes on, each stall rings")
                told = {**rung["once"], **dict.fromkeys(rung["late"], {})}
                self.assertEqual(stall_alarm.coming(left(), at("15:26:00"), told), [])
                self.assertEqual(self.look(at("15:30:00"), left(), rung), [], "once")
        # Another team's lines of mine silence nothing here.
        self.mine = {"40": at("15:24:00")}
        self.assertEqual(len(self.look(at("15:25:01"), left(), {})), 2)

    # Guards: two seats sat idle while another checked, work ready.
    def test_a_seat_idle_beside_ready_work_tells_its_owner_once(self):
        day = "2026-12-09"

        def sat(ready):
            return {"01": {"ups": [], "closed": 0.0, "busy": True, "woke": {}},
                    "10": {"ups": ["01"], "closed": at("18:13:00", day), "said": at("18:13:00", day),
                           "move": "Wait: session 01 checks AZ.", "ready": ready, "worked": at("18:00:00", day)},
                    "04": {"ups": ["10", "01"], "closed": at("18:13:00", day), "said": at("18:13:00", day),
                           "move": "Wait: GitHub's checks finish.", "worked": at("18:00:00", day)}}
        rung = {}
        self.assertEqual(self.look(at("18:15:59", day), sat(["BC", "BD"]), rung), [])
        self.assertEqual(self.look(at("18:16:00", day), sat(["BC", "BD"]), rung), [
            ("01", "Stall alarm: Seat idle. Sessions 04 and 10 sit idle since 18:13, "
                   "while session 10's plan holds BC and BD ready. Launch them.")])
        self.assertEqual(self.look(at("18:30:00", day), sat(["BC", "BD"]), rung), [], "told once")
        self.assertEqual(self.look(at("18:16:00", day), sat([]), {}), [], "no ready work, no ring")

    # Guards: an idle drive told 33 times in three hours, each line's own turn
    # restarting the stall's clock.
    def test_the_7_december_run_replayed_tells_one_line_not_31(self):
        day = "2026-12-07"
        drive = {"03": {"ups": [], "closed": at("13:37:00", day), "said": at("13:37:00", day),
                        "move": "Wait: session 04 builds.", "worked": at("13:30:00", day)},
                 "04": {"ups": ["03"], "closed": at("13:36:00", day), "said": at("13:36:00", day),
                        "move": "Wait: GitHub's checks finish.", "woke": {}, "worked": at("13:20:00", day)}}
        drive["03"]["woke"] = {"04": at("13:36:30", day)}
        rung, told = {}, []
        now = at("13:40:00", day)
        while now <= at("16:30:00", day):
            got = self.look(now, drive, rung)
            told += got
            if got:
                # The alarm's line opens 03's turn, which ends a minute on, on the same Wait.
                drive["03"] = {**drive["03"], "closed": now + 60, "said": now + 60}
            now += 60
        self.assertEqual(len(told), 1, told)
        self.assertTrue(told[0][1].startswith("Stall alarm: Whole drive idle."))


class Unfinished(Bell):
    """Seat 22 works mission HJ, under its lead 20; its objectives file is made up."""

    OPEN = "- [{}] The look holds.\n  Run: `true` → nothing\n"

    def setUp(self):
        import follow
        import launch
        import missions
        super().setUp()
        self.session, self.text = "a", self.OPEN.format(" ") * 2
        for what, name, fake in ((follow, "identity", lambda nn: {"title": nn, "session": self.session}),
                                 (launch, "teams", lambda ups: ups == ["20"]),
                                 (missions, "found", lambda nn: ("HJ", "HJ-objectives.md") if nn == "22" else ("", "")),
                                 (missions, "objectives_text", lambda path: self.text)):
            p = patch.object(what, name, fake)
            p.start()
            self.addCleanup(p.stop)
        self.now = at("13:57:00")

    def work(self, minutes: int, **changed) -> list:
        """What the passes of MINUTES typed, one a minute, seat 22 mid-turn unless CHANGED says otherwise."""
        self.typed.clear()
        sessions = waiting(**{"22": {"closed": 0.0, "busy": True, "move": "", **changed}})
        with patch.object(stall_alarm, "picture", lambda: sessions):
            for _ in range(minutes):
                self.now += 60
                stall_alarm.unfinished_once(self.now)
        return list(self.typed)

    # Guards: a session fixing its walk script over and over for 99 minutes, each guard reading it as healthy.
    def test_a_mission_marking_nothing_rings_its_lead_each_15_working_minutes(self):
        self.assertEqual(self.work(15), [])
        self.assertEqual(self.work(1), [("20", "Stall alarm: No objective finished. Session 22 worked 15 minutes on "
                                               "mission HJ, and marked no objective. Read its last turns, then type it "
                                               "what blocks, and the way around.")])
        self.assertEqual(self.work(14), [])
        (seat, line), = self.work(1)
        self.assertEqual(seat, "20")
        self.assertIn("worked 30 minutes", line)
        self.assertIn("Ring 2 in a row.", line)
        # A mark begins the count again: the next ring is a first one.
        self.text = self.OPEN.format("x") + self.OPEN.format(" ")
        self.assertEqual(self.work(15), [])
        self.assertNotIn("in a row", self.work(1)[0][1])
        # So does a fresh session on the seat.
        self.session = "b"
        self.assertEqual(self.work(15), [])

    # Guards: a mission too big for one session, marking an objective now and then, so nothing ever rang.
    def test_a_mission_an_hour_in_rings_its_lead_with_its_minutes_and_its_fullness(self):
        import context
        rang = []
        with patch.object(context, "percent", lambda rec, running: 38):
            for minute in range(1, 122):
                # A mark every ten minutes: the 15-minute ring never comes.
                if minute % 10 == 0:
                    self.text = self.OPEN.format("x") * (minute // 10) + self.OPEN.format(" ")
                rang += [(minute, *told) for told in self.work(1)]
        self.assertEqual([m for m, *_ in rang], [61, 121])
        self.assertEqual(rang[0][1:], ("20", "Stall alarm: An hour in. Session 22 worked 60 minutes on mission HJ, and "
                                             "is 38% full. Split its work, or hand it to a fresh session."))
        # A fresh session on the seat begins its hour again.
        self.session = "b"
        self.assertFalse([line for _, line in self.work(14) if "An hour in" in line])

    # Guards: a mission waiting on me, on another session or on my lock-in read as stuck.
    def test_waiting_never_counts_and_its_own_run_does(self):
        self.work(10)
        closed = {"closed": at("14:00:00"), "busy": False, "behind": True}
        for still in ({"move": "Ruling: retitle it.", **closed}, {"move": "Wait: session 14 lands its fix.", **closed},
                      {"busy": False}, {"failed": True}):
            with self.subTest(still):
                self.assertEqual(self.work(60, **still), [])
        self.assertEqual(len(self.work(6, move="Wait: my walk ends near 14:20.", **closed)), 1)
        self.text = "- [x] Walked.\n  Run: `true` → nothing\n- [ ] Locked.\n  Yours: my lock-in\n"
        self.assertEqual(self.work(60), [])


class NoBuzz(unittest.TestCase):
    # Guards: my ruling "Never buzz my phone, anywhere."
    def test_nothing_buzzes_my_phone(self):
        claude = os.path.dirname(HERE)
        for name in ("buzz", "PHONE", "AGAIN"):
            self.assertFalse(hasattr(stall_alarm, name), name)
        for rel in ("tools/sessions-dashboard.py", "tools/workstation.py", "lib/trial.py", "lib/stall_alarm.py"):
            with open(os.path.join(claude, rel)) as f:
                text = f.read()
            for word in ("import push", "nav.bell", "/sw.js", "%PUSH%"):
                self.assertNotIn(word, text, f"{rel}: {word}")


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
                return stall_alarm.advisor(drive)

    def test_the_seat_holding_the_list_is_the_one_that_lists_the_drive_else_the_first(self):
        held = {"01": ("01-advisor", ["08"]), "02": ("02-advisor", ["03"]), "03": ("03-driver", None),
                "04": ("04-x-second-advisor", ["03"])}
        self.assertEqual(self.found(held, ("01", "02", "03", "04"), {"03"}), "02")
        self.assertEqual(self.found(held, ("01", "03", "04"), {"03"}), "01")
        self.assertEqual(self.found(held, ("03", "04"), {"03"}), "", "a second advisor never counts")
        self.assertEqual(self.found(held, ("01", "02"), {"01", "02"}), "", "never a seat of the drive itself")


if __name__ == "__main__":
    unittest.main()
