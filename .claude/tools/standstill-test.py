#!/usr/bin/env python3
"""Check whom the standstill bell tells and in which words, never a real seat."""

import os
import sys
import unittest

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

    def test_an_idle_drive_tells_each_seat_driving_another(self):
        self.assertEqual(standstill.lines("idle", "99", "", at("21:04:21"), ["01", "99"]),
                         [("01", "My timer: your whole drive sits idle since 21:04."),
                          ("99", "My timer: your whole drive sits idle since 21:04.")])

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


if __name__ == "__main__":
    unittest.main()
