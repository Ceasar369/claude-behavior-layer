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
import typist  # noqa: E402
import unfinished  # noqa: E402


def at(clock: str, day: str = "2026-11-23") -> float:
    """DAY at `clock`, on this Mac, in epoch seconds."""
    return stall_alarm.epoch(f"{day}T{clock}")


def night(clock: str) -> float:
    return at(clock, "2026-12-03")


SILENT_22 = ("Stall alarm: Session silent. Session 22 sits silent since 15:11, and nothing it started runs. "
             "Send it its answer, its next work, or its stop.")


class Words(unittest.TestCase):
    # Guards: the alarm typing its line into the wrong session's pane, or under a name nobody knows.
    def test_each_line_opens_with_the_alarm_and_its_case(self):
        self.assertEqual(stall_alarm.silent_line("22", at("15:11:23")), SILENT_22)
        self.assertEqual(stall_alarm.late_line("Deploy, try 2", at("13:13:08", "2026-11-28"), ""),
                         "Stall alarm: Run overdue. Your run \"Deploy, try 2\" is late: it started at 13:13, and no "
                         "usual time is kept for it. Read its log now, and tell me what holds it.")
        self.assertEqual(set(stall_alarm.CASES.values()), {
            "Session silent", "Frozen mid-turn", "Run overdue", "Test run too slow", "No objective finished", "An hour in",
            "Server too busy"})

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

    # Guards: the alarm ringing while I work with an outside AI by hand, its record naming no transcript.
    def test_my_line_in_an_outside_ai_is_heard(self):
        import outside_talk
        import registry
        import transcripts
        with tempfile.TemporaryDirectory() as top:
            talk = os.path.join(top, "talk.jsonl")
            line = {"type": "user", "timestamp": "2026-12-07T19:00:00.000Z", "message": {"content": "Fix the rail."}}
            with open(talk, "w") as f:
                f.write(json.dumps(line) + "\n")
            mine = stall_alarm.epoch(transcripts.stamp(line)) + 59
            for ai in ("codex-1", "gemini-1"):
                with self.subTest(ai), patch.object(registry, "ROOT", top), patch.object(registry, "WORK", top), \
                        patch.object(registry, "entries", lambda: {"08": {"number": "08", "ai": ai, "transcript": ""}}), \
                        patch.object(outside_talk, "path", lambda rec: talk):
                    self.assertEqual(stall_alarm.my_last("08", mine - 600), mine)


class Bell(unittest.TestCase):
    """The alarm on a made-up drive: what it typed, and to whom."""

    def setUp(self):
        import page
        import panes
        import registry
        self.typed = []
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        # When I last typed into each session, by number.
        self.runs, self.late, self.mine, self.sentences = [], [], {}, []
        tab = type("Tab", (), {"slow_runs": lambda _, now, limit: list(self.runs),
                               "late_runs": lambda _, now: list(self.late), "human": lambda _, s: s,
                               "late_at": lambda _, since, usual: since + 600})()
        for what, name, fake in ((stall_alarm, "STATE", folder.name), (unfinished, "STATE", folder.name),
                                 (registry, "folder", lambda nn: os.path.join(self.root, nn)),
                                 (typist, "sentences", lambda nn, since: [s for s in self.sentences if s >= since]),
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
            stall_alarm.silent_once(rung.setdefault("silent", {}), now)
            stall_alarm.hang_once(rung.setdefault("hang", {}), now)
            stall_alarm.late_once(rung.setdefault("late", set()), now)
            stall_alarm.slow_once(rung.setdefault("slow", {}), now)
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
    # Bug: a session sat idle seven minutes, its turn's words matching none of the alarm's cases.
    def test_any_silent_session_rings_its_driver_once_whatever_its_words(self):
        for move in ("Wait: session 20, my team's lead, checks B2.", "Wait: GitHub's checks finish.",
                     "Ruling: grant line 7 of that file.", "The screens are drawn.", ""):
            with self.subTest(move):
                rung, drive = {}, waiting(**{"20": {"closed": 0.0, "busy": True}, "22": {"move": move}})
                self.assertEqual(self.look(at("15:14:22"), drive, rung), [])
                self.assertEqual(self.look(at("15:14:23"), drive, rung), [("20", SILENT_22)])
                # Its driver working on something else since never tells it twice.
                drive["20"]["worked"] = at("15:20:00")
                for clock in ("15:17:30", "15:30:00", "17:00:00"):
                    self.assertEqual(self.look(at(clock), drive, rung), [], f"silent at {clock}")
                # Its own work ends the silence: the next one is told again.
                drive["22"] = {**drive["22"], "closed": at("17:40:00"), "worked": at("17:35:00")}
                self.assertEqual([p for p, _ in self.look(at("17:43:00"), drive, rung)], ["20"])

    # Guards: a ring on a session whose own command, agent, session or capped reset still brings it back.
    def test_anything_a_session_started_keeps_it_from_ringing(self):
        for running in ({"busy": True}, {"pending": True}, {"behind": True}, {"started": True}, {"gone": True},
                        {"capped": at("15:40:00")}):
            with self.subTest(running):
                self.assertEqual(self.look(at("15:30:00"), waiting(**{"20": {"busy": True}, "22": running}), {}), [])
        # Its cap lifted and nothing moved: the silence counts from the reset.
        lifted = waiting(**{"20": {"busy": True}, "22": {"capped": at("15:40:00")}})
        self.assertEqual(self.look(at("15:42:59"), lifted, {}), [])
        self.assertEqual([p for p, _ in self.look(at("15:43:00"), lifted, {})], ["20"])
        # A lead whose mission works is not silent. Both silent: each rings its own driver.
        works = waiting(**{"22": {"closed": 0.0, "busy": True, "grew": at("15:29:00")}})
        self.assertEqual(self.look(at("15:30:00"), works, {}), [])
        self.assertEqual([p for p, _ in self.look(at("15:30:00"), waiting(), {})], ["06", "20"])

    # Guards: a session frozen mid-turn, silent, nobody told.
    def test_frozen_mid_turn_tells_each_seat_above_once(self):
        rung = {}
        frozen = waiting(**{"20": {"behind": True}, "22": {"closed": 0.0, "busy": True, "grew": at("15:00:00")}})
        self.assertEqual(self.look(at("15:09:59"), frozen, rung), [])
        got = self.look(at("15:10:00"), frozen, rung)
        self.assertEqual([p for p, _ in got], ["20", "06"])
        self.assertTrue(all(line.startswith("Stall alarm: Frozen mid-turn. Session 22 is silent since 15:00")
                            for _, line in got))
        self.assertEqual(self.look(at("15:30:00"), frozen, rung), [])

    # Guards: a ring typed into a drive I had paused.
    def test_a_hold_of_mine_rings_nobody(self):
        self.put("06", "drive/drive.json", {"state": "running", "thinker": "05"})
        self.assertEqual(len(self.look(at("15:30:00"), waiting(), {})), 2)
        self.put("06", "drive/drive.json", {"state": "paused", "thinker": "05", "at": "40"})
        self.assertEqual(self.look(at("15:30:00"), waiting(), {}), [])

    # Guards: a deploy waited at its door on a commit never pushed.
    def test_a_run_overdue_tells_its_own_session_once(self):
        self.late = [("18", "Deploy, try 2", at("13:13:08", "2026-11-28"), "")]
        rung = {}
        self.assertEqual([p for p, _ in self.look(at("13:40:00", "2026-11-28"), {}, rung)], ["18"])
        self.assertEqual(self.look(at("13:50:00", "2026-11-28"), {}, rung), [])

    # Bug: my press on a team's page held its idle lead's ring past ten minutes.
    def test_only_a_sentence_i_typed_there_holds_a_silent_sessions_ring(self):
        self.mine = {nn: at("15:10:00") for nn in ("06", "20", "22")}
        works = waiting(**{"20": {"busy": True}})
        self.assertEqual([p for p, _ in self.look(at("15:14:23"), works, {})], ["20"])
        self.sentences = ["2026-11-23T15:10:00"]
        self.assertEqual(self.look(at("15:14:23"), works, {}), [])

    # Bug: a question its driver had already put to me was typed into that driver again, three times.
    def test_a_question_its_driver_brought_me_never_rings(self):
        day, sessions, rung = "2026-12-18", self.asks_me(), {}
        sessions["02"].update(closed=0.0, busy=True)
        sessions["04"].update(mine=False, shown=True)
        for clock in ("14:49:00", "14:51:41", "15:08:42", "18:00:00"):
            self.assertEqual(self.look(at(clock, day), sessions, rung), [], f"silent at {clock}")
            # Its driver handed over since, and the conversation that told me gone: still told.
            sessions["04"]["shown"] = False
        self.assertEqual(self.rings(), ["asked of 04 since 14:48: its driver 02 brought it to me"])
        # One its driver never brought me still rings.
        self.assertEqual([p for p, _ in self.look(at("14:51:41", day), sessions, {})], ["02"])

    # Bug: one bare line of a driver's told me of a question, with no move, and the alarm rang on it all the same.
    def test_what_brings_me_a_question_is_a_sentence_to_me_naming_its_session(self):
        for words in ("Session 04's drawing waits for your feedback, on its own page.",
                      "# Your page is drawn\n\nSession 04 needs your look to build it.\n\n**Done**\n\n- Placed a note.",
                      "**Running**\n\n- Session 07 builds.\n\n**Your move**\n\nAction: on session 04's tab, pick v1 or v2."):
            self.assertTrue(stall_alarm.brings(words, "04"), words)
        for words in ("Wait: session 04 builds its map.", "Session 05 needs your look.", "",
                      "**Running**\n\n- Session 04 finishes your page; I asked for an hour.\n\n**Your move**\n\nWait: it ends.",
                      "**Done**\n\n- Session 04 saved your words.\n\n**Your move**\n\nAction: send my verdicts on session 99's page."):
            self.assertFalse(stall_alarm.brings(words, "04"), words)

    def rings(self) -> list:
        """Each line the alarm's log holds, its time aside."""
        try:
            with open(os.path.join(self.root, stall_alarm.LOG)) as f:
                return [line.split(" ", 1)[1].strip() for line in f]
        except FileNotFoundError:
            return []

    def asks_me(self) -> dict:
        """A session launched to work with me asks me about its map; its launcher, idle, asks me something else."""
        day = "2026-12-18"
        return {"02": {"ups": [], "closed": at("15:03:22", day), "said": at("15:03:22", day), "woke": {},
                       "move": "Ruling: the speed change stays."},
                "04": {"ups": ["02"], "closed": at("14:48:41", day), "said": at("14:48:41", day), "woke": {},
                       "worked": at("14:48:25", day), "mine": True, "move": "Action: send your feedback on the map."}}

    # Guards: a question only I could answer, typed into the launcher of the session asking it.
    def test_a_question_of_a_session_i_speak_with_tells_me_once_never_its_launcher(self):
        day, sessions, rung = "2026-12-18", self.asks_me(), {}
        self.assertEqual(self.look(at("15:03:40", day), sessions, rung), [])
        self.assertEqual(self.rings(), [])
        self.assertEqual(self.look(at("15:03:41", day), sessions, rung), [], "its launcher hears nothing")
        self.assertEqual(self.rings(), ["asked of 04 since 14:48: told me"])
        # My last line there grows old, so the session reads as its driver's again: the question was told.
        sessions["04"]["mine"] = False
        sessions["02"] = {**sessions["02"], "closed": 0.0, "busy": True}
        for clock in ("15:06:42", "15:30:00"):
            self.assertEqual(self.look(at(clock, day), sessions, rung), [], f"silent at {clock}")
        self.assertEqual(len(self.rings()), 1)

    # Guards: each restart of 1100 forgot what was told, so one question was typed twice in 65 seconds.
    def test_a_restart_of_1100_tells_nothing_twice(self):
        class Stopped(Exception):
            pass

        def run(clock: str, sessions: dict) -> list:
            """Whom 1100, started at CLOCK and stopped after one round, typed to."""
            self.typed.clear()
            with patch.object(stall_alarm, "picture", lambda: sessions), \
                    patch.object(stall_alarm.time, "time", lambda: at(clock, "2026-12-18")), \
                    patch.object(stall_alarm.time, "sleep", side_effect=Stopped), self.assertRaises(Stopped):
                stall_alarm.watch()
            return [seat for seat, _ in self.typed]
        driven = self.asks_me()
        driven["02"].update(closed=0.0, busy=True)
        driven["04"]["mine"] = False
        self.late = [("18", "Proof", at("14:00:00", "2026-12-18"), "")]
        self.assertEqual(run("15:08:42", driven), ["02", "18"])
        self.assertEqual(run("15:09:47", driven), [])
        # A new question, after new work, is told.
        driven["04"].update(worked=at("15:12:00", "2026-12-18"), closed=at("15:13:00", "2026-12-18"),
                            said=at("15:13:00", "2026-12-18"))
        self.assertEqual(run("15:16:00", driven), ["02"])
        self.assertEqual(run("15:17:00", driven), [])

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
                             ["Stall alarm: Session silent. Session 12"])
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
            return {"20": {"ups": [], "closed": 0.0, "busy": True},
                    "22": {"ups": ["20"], "closed": at("15:11:23"), "move": "Wait: session 20, my team's lead, checks B2."},
                    "23": {"ups": ["20"], "closed": 0.0, "busy": True, "grew": at("15:24:00")}}
        for typed_in in ("20", "22", "23"):
            with self.subTest(typed_in=typed_in):
                self.mine, rung = {typed_in: at("15:10:00")}, {}
                self.sentences = ["2026-11-23T15:10:00"]
                self.late = [("23", "Proof", at("14:00:00"), "")]
                self.assertEqual(self.look(at("15:25:00"), left(), rung), [], "I work with the team")
                # What the Info panel says is coming is what then rings, and once rung, nothing is.
                self.assertEqual(stall_alarm.coming(left(), at("15:20:00"), {}),
                                 [{"at": at("15:25:00"), "about": ["22"], "to": ["20"]},
                                  {"at": at("15:25:00"), "about": ["23"], "to": ["23"]}])
                got = self.look(at("15:25:01"), left(), rung)
                self.assertEqual([p for p, _ in got], ["20", "23"], "fifteen minutes on, each stall rings")
                told = {**rung["silent"], **dict.fromkeys(rung["late"], {})}
                self.assertEqual(stall_alarm.coming(left(), at("15:26:00"), told), [])
                self.assertEqual(self.look(at("15:30:00"), left(), rung), [], "once")
        # Another team's lines of mine silence nothing here.
        self.mine, self.sentences = {"40": at("15:24:00")}, []
        self.assertEqual(len(self.look(at("15:25:01"), left(), {})), 2)

    # Guards: eight builders, each marked and waiting on its stage's tester, each rung as left idle.
    def test_a_builder_waiting_on_its_tester_rings_nobody(self):
        def stage(tester, *ready):
            return {"01": {"ups": [], "closed": 0.0, "busy": True},
                    "20": {"ups": ["01"], "closed": 0.0, "busy": True, "woke": {"22": at("15:11:30")}, "ready": list(ready)},
                    "22": {"ups": ["20", "01"], "closed": at("15:11:23"), "said": at("15:11:23"), "tester": tester,
                           "move": "Wait: mission AC tests my stage. Session 20, my lead, launches it."}}
        self.assertEqual(self.look(at("15:20:00"), stage("AC", "BD"), {}), [])
        # Its tester ready and never launched rings. So does a builder no tester holds.
        for held in (stage("AC", "AC"), stage("")):
            self.assertEqual(self.look(at("15:20:00"), held, {}), [("20", SILENT_22)])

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
        self.assertTrue(told[0][1].startswith("Stall alarm: Session silent. Session 04 "))


class Unfinished(Bell):
    """Seat 22 works mission HJ, under its lead 20; its objectives file is made up."""

    OPEN = "- [{}] The look holds.\n  Run: `true` → nothing\n"
    ID = "00000000-0000-0000-0000-{:012d}"
    CLOSED = {"closed": at("14:00:00"), "busy": False}

    def setUp(self):
        import launch
        import missions
        import registry
        super().setUp()
        self.session, self.mission, self.text = self.ID.format(1), "HJ", self.OPEN.format(" ") * 2
        self.advisor = "01-advisor"
        for what, name, fake in ((registry, "entries", lambda: {
                                     "22": {"title": "22-hj-look", "session_id": self.session},
                                     "20": {"title": "20-team"}, "06": {"title": self.advisor}}),
                                 (launch, "teams", lambda ups: ups == ["20"]),
                                 (missions, "found", lambda nn: (self.mission, f"{self.mission}-objectives.md")
                                  if nn == "22" and self.mission else ("", "")),
                                 (missions, "objectives_text", lambda path: self.text)):
            p = patch.object(what, name, fake)
            p.start()
            self.addCleanup(p.stop)
        self.now = at("13:57:00")

    def work(self, minutes: int, absent: bool = False, **changed) -> list:
        """What the passes of MINUTES typed, one a minute, seat 22 mid-turn unless CHANGED says otherwise."""
        self.typed.clear()
        sessions = waiting(**{"22": {"closed": 0.0, "busy": True, "move": "", **changed}})
        if absent:
            del sessions["22"]
        with patch.object(stall_alarm, "picture", lambda: sessions):
            for _ in range(minutes):
                self.now += 60
                stall_alarm.unfinished_once(self.now)
        return list(self.typed)

    def hand(self) -> None:
        """Seat 22 handed to a fresh session, its last conversation saved as a handover saves it."""
        import handover
        folder = os.path.join(self.root, "22", handover.HANDOVERS)
        os.makedirs(folder, exist_ok=True)
        n = len(os.listdir(folder)) + 1
        with open(os.path.join(folder, f"{n}.md"), "w") as f:
            f.write(f"# Seat 22\nTranscript: /made/up/{self.session}.jsonl\n")
        self.session = self.ID.format(n + 1)

    def marking(self, minutes: int, **changed) -> list:
        """work(), a mark every ten minutes, so the 15-minute ring never comes: each line typed, with its minute."""
        rang = []
        for minute in range(1, minutes + 1):
            if minute % 10 == 0:
                self.text = self.OPEN.format("x") + self.text
            rang += [(minute, *told) for told in self.work(1, **changed)]
        return rang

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
        self.hand()
        self.assertFalse([line for _, line in self.work(15) if "No objective" in line])

    # Guards: a mission too big for one session, marking an objective now and then, so nothing ever rang.
    def test_an_hour_in_rings_its_lead_then_each_30_minutes_the_seat_driving_it_too(self):
        rang = self.marking(121)
        self.assertEqual([(m, seat) for m, seat, _ in rang],
                         [(61, "20"), (91, "20"), (91, "06"), (121, "20"), (121, "06")])
        self.assertTrue(rang[0][2].startswith(
            "Stall alarm: An hour in. Session 22 has taken 60 minutes on mission HJ, its waits on me aside. "
            "It used 1 seat, and has 2 of 8 objectives left."), rang[0][2])
        self.assertIn("taken 90 minutes", rang[1][2])
        self.assertIn("Session 06, which drives session 20: pick one end now.", rang[1][2])

    # Bug: each fresh session on a seat began its hour again, so a mission ran three seats and its lead never heard.
    def test_the_hour_runs_through_each_handover_and_the_15_minutes_begin_again(self):
        self.work(14)
        self.hand()
        self.assertEqual(self.work(14), [], "a fresh session's 15 minutes begin again")
        # Between two sessions, nothing runs in the seat.
        self.work(5, gone=True, **self.CLOSED)
        self.hand()
        rang = self.marking(40)
        self.assertEqual([(m, seat) for m, seat, _ in rang], [(28, "20")])
        self.assertIn("It used 3 seats", rang[0][2])

    # Bug: a mission waiting on other sessions stood still, so its lead never heard of it.
    def test_the_hour_runs_while_another_session_is_awaited(self):
        for wait in ({"move": "Wait: session 14 lands its fix."}, {"move": "Wait: mission AC tests my stage."},
                     {"move": "Ruling: my lead names the file.", "mine": False}):
            with self.subTest(wait):
                self.mission += "x"
                self.assertEqual(self.work(60, **self.CLOSED, **wait), [])
                (seat, line), = self.work(1, **self.CLOSED, **wait)
                self.assertEqual(seat, "20")
                self.assertIn("An hour in. Session 22 has taken 60 minutes", line)
        # Each line marked and its tester awaited, it has not ended.
        self.mission, self.text = "HK", self.OPEN.format("x")
        self.assertIn("0 of 1 objectives left", self.work(61, **self.CLOSED, move="Wait: mission AC tests my stage.")[0][1])

    # Bug: with only lines of mine left, a wait on another session stopped the clock too.
    def test_only_my_lines_left_the_hour_runs_while_another_session_is_awaited(self):
        self.text = "- [ ] Locked.\n  Yours: my lock-in\n"
        self.assertEqual([seat for seat, _ in self.work(61, **self.CLOSED, move="Wait: session 14 lands its fix.")], ["20"])

    # Bug: a seat whose pane took no line at the second ring heard nothing for 30 minutes more.
    def test_a_seat_the_second_ring_missed_is_told_once_its_pane_takes_a_line(self):
        import page
        self.marking(90)
        with patch.object(page, "typable", lambda nn, ok: ("A dialog waits." if nn == "06" else "", {}, nn)):
            self.assertEqual([seat for _, seat, _ in self.marking(3)], ["20"])
        self.assertEqual([seat for _, seat, _ in self.marking(20)], ["06"])

    # Bug: a drive I resumed after a pause rang as stuck twice in a row, on work done before the pause.
    def test_a_paused_drive_begins_its_15_minutes_again(self):
        self.work(29)
        self.work(60, absent=True)
        self.assertEqual(self.work(15), [])

    def test_the_seats_used_are_the_missions_own(self):
        self.work(2)
        self.hand()
        self.work(2)
        self.mission = "HK"
        self.assertIn("It used 1 seat,", self.marking(61)[-1][2])

    def test_time_waiting_on_me_never_counts(self):
        self.marking(50)
        for still in ({"move": "Ruling: retitle it.", "mine": True}, {"move": "Ruling: retitle it.", "shown": True},
                      {"dialog": True, "closed": 0.0}):
            with self.subTest(still):
                self.assertEqual(self.work(60, **{**self.CLOSED, **still}), [])
        # Its drive paused by me, it leaves the picture whole.
        self.assertEqual(self.work(60, absent=True), [])
        # Only my lock-in left.
        marked, self.text = self.text, "- [x] Walked.\n  Run: `true` → nothing\n- [ ] Locked.\n  Yours: my lock-in\n"
        self.assertEqual(self.work(60, **self.CLOSED), [])
        self.assertEqual(self.work(60, **self.CLOSED, move="Wait: your lock-in."), [])
        self.text = marked
        self.assertEqual([seat for _, seat, line in self.marking(12) if "An hour in" in line], ["20"])

    def test_another_mission_or_a_later_session_on_the_number_starts_from_zero(self):
        self.marking(50)
        self.mission = "HK"
        self.assertFalse([line for _, _, line in self.marking(50) if "An hour in" in line])
        # Another session on number 22, no handover between them.
        self.session = self.ID.format(9)
        self.assertFalse([line for _, _, line in self.marking(50) if "An hour in" in line])

    # Guards: a session my advisor drives, on no team, working for hours unheard.
    def test_a_session_my_advisor_drives_is_timed_with_or_without_a_mission(self):
        def drive(minutes):
            self.typed.clear()
            with patch.object(stall_alarm, "picture", lambda: {
                    "06": {"ups": [], "closed": 0.0, "busy": True},
                    "22": {"ups": ["06"], "closed": 0.0, "busy": True, "move": ""}}):
                for _ in range(minutes):
                    self.now += 60
                    stall_alarm.unfinished_once(self.now)
            return list(self.typed)
        self.mission, self.text = "", ""
        self.assertEqual(drive(60), [])
        (seat, line), = drive(1)
        self.assertEqual(seat, "06")
        self.assertIn("Session 22 has taken 60 minutes, its waits on me aside. It used 1 seat, and lists no objectives.", line)
        self.assertEqual(drive(29), [])
        (seat, line), = drive(1)
        self.assertEqual(seat, "06")
        self.assertIn("Nobody drives you: pick one end now.", line)
        # A session any other seat drives is not timed.
        self.advisor, self.session = "06-screens", self.ID.format(8)
        self.assertEqual(drive(120), [])

    # Guards: my advisor, driving a team lead for my night, rung about that lead every 30 minutes.
    def test_a_team_lead_my_advisor_drives_is_never_timed_and_its_missions_are(self):
        import registry
        held = {**registry.entries(), "07": {"title": "07-look", "session_id": self.ID.format(7)},
                "20": {"title": "20-team", "session_id": self.ID.format(20)}}
        up = {"closed": 0.0, "busy": True, "move": ""}
        sessions = {"06": {**up, "ups": []}, "20": {**up, "ups": ["06"]}, "22": {**up, "ups": ["20", "06"]},
                    "07": {**up, "ups": ["06"]}}
        with patch.object(registry, "entries", lambda: held), patch.object(stall_alarm, "picture", lambda: sessions):
            for _ in range(91):
                self.now += 60
                stall_alarm.unfinished_once(self.now)
        hours = [(line.split(" has taken")[0][-2:], seat) for seat, line in self.typed if "An hour in" in line]
        self.assertEqual(sorted(hours), [("07", "06"), ("07", "06"), ("22", "06"), ("22", "20"), ("22", "20")])

    def test_the_info_panel_says_each_hour_ring_coming(self):
        def coming():
            sessions = waiting(**{"22": {**self.CLOSED, "behind": True, "move": "Wait: session 14 lands its fix."}})
            return stall_alarm.coming(sessions, self.now, {})
        self.work(59, **self.CLOSED, move="Wait: session 14 lands its fix.")
        self.assertEqual(coming(), [{"at": self.now + 120, "about": ["22"], "to": ["20"]}])
        self.work(31, **self.CLOSED, move="Wait: session 14 lands its fix.")
        self.assertEqual(coming(), [{"at": self.now + 60, "about": ["22"], "to": ["20", "06"]}])

    # Guards: a mission waiting on me, on another session or on my lock-in read as stuck.
    def test_waiting_never_counts_as_stuck_and_its_own_run_does(self):
        stuck = lambda typed: [line for _, line in typed if "No objective finished" in line]
        self.work(10)
        closed = {**self.CLOSED, "behind": True}
        for still in ({"move": "Ruling: retitle it.", **closed}, {"move": "Wait: session 14 lands its fix.", **closed},
                      {"busy": False}, {"failed": True}):
            with self.subTest(still):
                self.assertEqual(stuck(self.work(60, **still)), [])
        self.assertEqual(len(stuck(self.work(6, move="Wait: my walk ends near 14:20.", **closed))), 1)
        self.text = "- [x] Walked.\n  Run: `true` → nothing\n- [ ] Locked.\n  Yours: my lock-in\n"
        self.assertEqual(stuck(self.work(60)), [])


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



class BusyServer(Bell):
    """The guard on a made-up Mac, and the alarm on its findings: the shared servers' starter, 91, its watcher, and a server."""

    def setUp(self):
        super().setUp()
        import importlib.util
        import page
        import registry
        spec = importlib.util.spec_from_file_location("memory_guard", os.path.join(HERE, "memory-guard.py"))
        self.mg = mg = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mg)
        self.listening = getattr(mg, "listening", None)
        self.guard = mg.Guard(2.0, False, mg.Store(os.path.join(self.root, "guard")))
        self.now, self.used, self.rung = 1_800_000_000.0, 0, {}
        row = lambda up, name, cpu: (up, os.getuid(), name, 2**20, "/opt/node", 1, 0, cpu)
        page_ = type("Page", (), {"findings": lambda _: self.guard.st.findings()})()
        for what, name, fake in (
                (mg, "table", lambda: {1: row(0, "launchd", 0), 91: row(1, "python", 0), 92: row(91, "node", 0),
                                       93: row(92, "node", self.used)}),
                (mg, "environment", lambda pid: (["python", ".claude/tools/band-start.py"], {"CLAUDE_CODE_SESSION_ID": "s13"}) if pid == 91
                 else (["node"], {})),
                (mg, "sessions_now", lambda t=None: {7: {"number": "13", "id": "s13", "idle": 0}}),
                (mg, "cpu_ticks", lambda: (0, 0, 0, 0)), (mg, "started", lambda pid: 1 if pid in (91, 92, 93) else 0),
                (mg, "say", lambda line: None), (mg, "listening", lambda pid: [3900] if pid == 93 else []),
                (mg, "PORTS", {3900: "Web app's backend"}),
                (registry, "entries", lambda: {"01": {}, "10": {}, "13": {}}), (page, "tool", lambda name: page_)):
            p = patch.object(what, name, fake, create=True)
            p.start()
            self.addCleanup(p.stop)

    def lead(self, state: str) -> None:
        self.put("10", "drive.json", {"drive": "plan", "state": state})

    def runs_at(self, percent: int, minutes: int) -> list:
        """The server at PERCENT of a core for MINUTES, the guard looking every 5 seconds, the alarm every minute; what it typed."""
        self.typed.clear()
        for i in range(minutes * 12):
            self.now, self.used = self.now + 5, self.used + percent * 5 * 10**7
            self.guard.scan(self.now)
            self.guard.watcher(self.now)
            if i % 12 == 11:
                stall_alarm.server_once(self.rung, self.now)
        return list(self.typed)

    # Guards: one server at 142% of a core for hours, every rule of the guard passing band 00 by.
    def test_a_server_over_half_a_core_for_ten_minutes_tells_the_lead_once_and_a_burst_nobody(self):
        self.lead("running")
        self.assertEqual(self.runs_at(400, 3) + self.runs_at(5, 9), [], "a burst, its mean over half a core all the same")
        self.assertEqual(self.runs_at(142, 9), [])
        self.assertEqual(self.runs_at(142, 30), [("10", "Stall alarm: Server too busy. The Web app's backend, port "
                                                        "3900, used 142% of a core for 10 minutes. Nothing was stopped.")])
        # The guard starts again while the server is still busy: it is the same news.
        self.guard = self.mg.Guard(2.0, False, self.guard.st)
        self.guard.known = {f["id"]: f for f in self.guard.st.findings()}
        self.assertEqual(self.runs_at(142, 15), [])
        self.assertEqual(self.runs_at(5, 2), [])
        self.assertEqual(self.guard.st.findings(), [], "calm again, its row closes")

    def test_with_no_team_running_its_line_stands_among_the_guards_findings(self):
        self.lead("ended")
        self.assertEqual(self.runs_at(142, 12), [])
        self.assertIn("port 3900, used 142% of a core for 10 minutes", self.guard.st.findings()[0]["line"])

    def test_a_server_is_known_by_the_port_it_listens_on(self):
        import socket
        with socket.create_server(("127.0.0.1", 0)) as s:
            self.assertIn(s.getsockname()[1], self.listening(os.getpid(), 20))

    # Guards: a busy Mac's slow port search read as a server with no port, and nothing said.
    def test_a_slow_port_search_is_said_and_asked_again_never_read_as_no_port(self):
        import socket
        import subprocess
        real, asked, said = subprocess.run, [], []

        def slow(cmd, timeout, **rest):
            """A search taking 3 seconds."""
            asked.append(timeout)
            if timeout < 3:
                raise subprocess.TimeoutExpired(cmd, timeout)
            return real(cmd, timeout=timeout, **rest)
        self.lead("running")
        with patch.object(subprocess, "run", slow), socket.create_server(("127.0.0.1", 0)) as s:
            self.assertIn(s.getsockname()[1], self.listening(os.getpid(), 20))
            asked.clear()
            with patch.object(self.mg, "listening", self.listening), patch.object(self.mg, "say", said.append):
                self.assertEqual(self.runs_at(142, 13), [])
        self.assertGreater(len(asked), 1, "asked again")
        self.assertLessEqual(max(asked), 0.2, "the guard is held no longer")
        self.assertEqual([line for line in said if "port search gave no answer" in line and "pid 93" in line], said)
        self.assertEqual(len(said), len(asked))
        self.assertEqual(len(self.runs_at(142, 2)), 1, "the search answers: the lead hears")


if __name__ == "__main__":
    unittest.main()
