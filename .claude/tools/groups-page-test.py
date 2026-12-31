#!/usr/bin/env python3
"""Reason: the flow I ruled, walked whole. Check what groups sessions, where a group stands, that my rail and my Groups page draw the same groups, that a Silent move types in no pane and ends no drive, and that a Tell move types one line into each session it touches."""

import contextlib
import importlib.util
import json
import os
import shutil
import sys
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import advising  # noqa: E402
import follow  # noqa: E402
import panes  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import ties  # noqa: E402
import trial  # noqa: E402

spec = importlib.util.spec_from_file_location("groups_page_test", os.path.join(HERE, "groups-page.py"))
groups = importlib.util.module_from_spec(spec)
spec.loader.exec_module(groups)


class Groups(unittest.TestCase):
    """The made-up sessions: 01 an advisor, 05, 07 and 08 alone, and team 10 with 11, and 12, its process gone."""

    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)
        for nn, name in (("01", "advisor"), ("07", "built"), ("08", "other")):
            self.w.session(nn, name)

    def launched(self, nn, by, draws=None):
        """One session as another's launch leaves it: tied to its launcher, and on its advisor's list."""
        self.w.held[nn].update(ties.tie(by, self.w.held, draws=draws))
        self.w.put(nn, registry.RECORD, json.dumps(self.w.held[nn], indent=2) + "\n")
        trial.forget()
        advising.adopt(by, nn)

    def press(self, *moves):
        """The page's Move: each move as (sessions, a session of the group joined or "", its switch when pressed)."""
        trial.forget()
        sent = [dict(zip(("who", "to", "tell"), m)) for m in moves]
        got = groups.take({"act": ["send"], "moves": [json.dumps(sent)]})
        return got if isinstance(got, str) else got.run()

    @contextlib.contextmanager
    def typed(self):
        """Every line typed into a pane while the block runs, as (its session, the line)."""
        lines = []
        of = lambda pane: next(n for n, r in self.w.held.items() if r["pane"] == pane)
        with patch.object(panes, "say", side_effect=lambda pane, line, **more: lines.append((of(pane), line)) or True):
            yield lines

    def rail(self):
        """Each group on the rail, in order, its head to every other session drawn with it."""
        # The page must hold each group the rail draws, its stopped session too, and no other.
        trial.forget()
        got = groups.station.model()
        rail = {h: sorted({n for t in (h, *got["hubs"][h]["teams"]) for n in (t, *got["hubs"][t]["members"])} - {h})
                for h in got["rail"]}
        on_page = sorted(ns for ns in groups.world()["groups"].values() if len(ns) > 1)
        self.assertEqual(on_page, sorted(sorted([h, *ns]) for h, ns in rail.items() if ns))
        return rail

    # Guards: a session I think with, drawn apart from the one that launched it and waits for its finish.
    def test_a_launched_session_stands_with_its_launcher_while_it_waits_for_it(self):
        for with_me in (True, False):
            self.launched("08", "01")
            follow.launched("01", "08", with_me)
            self.assertEqual(self.rail()["01"], ["08"])
            follow.take("01", "08", "its finish", "it stops")
            self.assertEqual(self.rail()["01"], ["08"])
            follow.release("01", ["08"])
            self.assertEqual((self.rail()["01"], self.rail()["08"]), ([], []))
        # A drive of a session another launched joins none.
        successor.take("05", ["08"])
        self.assertEqual(self.rail(), {"01": [], "05": [], "07": [], "08": [], "10": ["11", "12"]})
        # Its advisor still sees what it launched.
        self.assertEqual([r[0] for r in groups.advisor.seen("01")], ["08"])

    # Guards: an advisor apart from its team, or the pair drawn near the rail's bottom, at that team's number.
    def test_an_advisor_stands_atop_each_team_it_advises_at_its_own_place(self):
        groups.advisor.keep_list("01", ["08", "10"])
        rail = self.rail()
        self.assertEqual(list(rail), ["10", "05", "07", "08"])
        self.assertEqual(rail["10"], ["01", "11", "12"])
        # Two teams: one band, both inside it.
        self.w.session("20", "second-team")
        self.w.put("20", "stages.json", json.dumps({"stages": [{"name": "Stage A", "missions": []}]}))
        groups.advisor.keep_list("01", ["10", "20"])
        self.assertEqual(self.rail()["01"], ["10", "11", "12", "20"])

    # Guards: sessions an advisor launched and drove in full, each alone on my rail.
    def test_a_launched_session_driven_in_full_joins_its_launcher(self):
        for by, head in (("05", "05"), ("11", "10"), ("01", "01")):
            self.launched("08", by)
            for why in ("", *successor.LAUNCHED):
                with self.subTest(by=by, why=why):
                    successor.take(by, ["08"], launched=why)
                    self.assertIn("08", self.rail()[head])
                    successor.release(by, ["08"])
                    self.assertEqual(self.rail()["08"], [])

    # Guards: a driving advisor drawn under the lowest number it drives, wearing one badge, or its group out of number order.
    def test_an_advisor_then_each_driver_stands_above_the_rest(self):
        for nn, name in (("02", "low"), ("98", "far"), ("99", "sessions-advisor")):
            self.w.session(nn, name)
        for nn, by in (("05", "99"), ("98", "99"), ("02", "98")):
            self.launched(nn, by)
            successor.take(by, [nn])
        self.rail()
        got = groups.station.model()
        self.assertEqual(got["rail"], ["01", "07", "08", "10", "99"])
        self.assertEqual(got["hubs"]["99"]["members"], ["98", "02", "05"])
        self.assertEqual([got["sessions"][n]["roles"] for n in ("99", "98", "02")], [["advisor", "driver"], ["driver"], []])

    # Guards: a prototype's holder and its Codex and Gemini drawers drawn inside an advisor's group, or apart.
    def test_a_prototypes_holder_and_its_drawers_are_one_group(self):
        prototypes = groups.station.views.prototypes
        app = os.path.join(self.w.root, "prototypes")
        home = os.path.join(app, "look")
        os.makedirs(home)
        self.launched("05", "01")
        self.w.put("05", registry.PROTOTYPE, "look\n")
        for nn, ai in (("02", "codex-1"), ("03", "gemini-1"), ("04", "codex-1")):
            self.w.session(nn, "drawer")
            self.w.held[nn]["ai"] = ai

        def drew(*variations):
            with open(os.path.join(home, "g1.json"), "w") as f:
                json.dump({"generation": 1, "variations": [{"id": f"v{n}", "by": by, "session": nn}
                                                           for n, (by, nn) in enumerate(variations, 1)]}, f)

        def together(nn):
            return next(sorted([h, *ns]) for h, ns in self.rail().items() if nn in (h, *ns))

        def drawing():
            trial.forget()
            return {n: s["draws"] for n, s in groups.station.model()["sessions"].items() if s["draws"]}
        with patch.object(prototypes, "APP", app):
            # Another AI the holder launched draws before any round names it; one launched elsewhere does not.
            for nn in ("02", "03", "04"):
                self.launched(nn, "05" if nn != "04" else "08")
            self.assertEqual((together("05"), together("04")), (["02", "03", "05"], ["04", "08"]))
            self.assertEqual(drawing(), {"02": "05", "03": "05", "04": "08"})
            # A Claude drawer joins at its launch; another AI launched for other work wears no drawer's mark.
            for nn, draws in (("07", True), ("03", False)):
                self.launched(nn, "05", draws)
            self.assertEqual((together("07"), drawing()), (["02", "03", "05", "07"], {"02": "05", "04": "08", "07": "05"}))
            self.launched("03", "05")
            self.launched("07", "08")
            # A drawer launched elsewhere, a Claude one too, joins once the round names it.
            drew(("Codex", "04"), ("Claude", "07"))
            self.assertEqual(together("05"), ["02", "03", "04", "05", "07", "08"])
            self.assertEqual(drawing(), {"02": "05", "03": "05", "04": "08", "07": "05"})
            # A number claimed again after the round is no drawer's.
            self.w.held["07"]["claimed"] = "2099-01-01T09:00:00"
            self.launched("07", "08")
            self.assertEqual((together("05"), together("07")), (["02", "03", "04", "05", "08"], ["07"]))
            # The holder lets the prototype go: those it launched stay beside it.
            os.remove(prototypes.subject_file("05"))
            self.assertEqual(together("05"), ["02", "03", "05"])

    # Guards: a Silent move telling an advisor, which then let the session go; and one drawn only on the page.
    def test_a_silent_move_types_nothing_and_changes_no_drive(self):
        self.launched("08", "01")
        successor.take("01", ["08"], pressed=True)
        with self.typed() as lines:
            # No switch pressed, then Silent pressed.
            self.assertEqual(self.press((["08"], "01"), (["07"], "01")), "")
            self.assertEqual(self.rail()["01"], ["07", "08"])
            self.assertEqual(self.press((["08"], "", False)), "")
        self.assertEqual(self.rail(), {"01": ["07"], "05": [], "08": [], "10": ["11", "12"]})
        self.assertEqual(lines, [])
        self.assertEqual([r[0] for r in groups.advisor.seen("01")], ["07", "08"])
        self.assertEqual(successor.driven("08"), "01")

    def test_a_tell_move_types_one_line_into_each_session_it_touches(self):
        with self.typed() as lines:
            # Joining: the session moved and the group's own are told; a Silent move beside it tells nobody.
            self.assertEqual(self.press((["07"], "01", True), (["08"], "05", False)), "")
            rest = "Nothing to do. Carry on as you were."
            self.assertEqual(lines, [("01", f"I moved session 07 into your group. {rest}"),
                                     ("07", f"I moved you into a group with session 01. {rest}")])
            # A whole team, two Tell moves meeting in one group: still one line each, and 12, stopped, gets none.
            lines.clear()
            self.assertEqual(self.press((["10", "11", "12"], "01", True), (["08"], "01", True)), "")
            self.assertEqual([nn for nn, _ in lines], ["01", "05", "07", "08", "10", "11"])
            self.assertEqual(dict(lines)["01"], "I moved sessions 10, 11 and 12 into your group. "
                                                f"I moved session 08 into your group. {rest}")
            self.assertEqual(dict(lines)["05"], f"I moved session 08 out of your group. {rest}")
            # Taken out: those it leaves are told too.
            lines.clear()
            self.assertEqual(self.press((["07"], "", True)), "")
            self.assertEqual([nn for nn, _ in lines], ["01", "07", "08", "10", "11"])
            self.assertEqual(dict(lines)["07"], "I moved you out of your group with sessions 01, 08, 10, 11 and 12. "
                                                + rest)

    def test_a_tell_move_that_cannot_reach_a_session_says_so(self):
        # A dialog waits in 01: nothing moves, nobody is told.
        self.w.session("01", "advisor", "waiting")
        before = self.rail()
        with self.typed() as lines:
            self.assertEqual(self.press((["07"], "01", True)), "A dialog waits in session 01's pane. Nothing changed.")
        self.assertEqual((lines, self.rail()), ([], before))
        # A pane that takes no line: the move stands, and the page says who was not told.
        self.w.session("01", "advisor")
        with patch.object(panes, "say", return_value=False):
            got = self.press((["07"], "01", True))
        self.assertIsInstance(got, groups.serve.Said)
        self.assertEqual(got, "Sessions 01 and 07 were not told.")
        self.assertEqual(self.rail()["01"], ["07"])

    # Guards: a session drawn in an advisor's group that this advisor never sees.
    def test_an_advisor_sees_each_session_i_give_it(self):
        self.w.session("06", "other-advisor")
        seen = lambda a: [r[0] for r in groups.advisor.seen(a)]
        self.launched("08", "06")
        successor.take("06", ["08"], pressed=True)
        self.assertEqual(self.press((["08"], "01"), (["10", "11", "12"], "01")), "")
        # The other advisor lets go of its list, and keeps its drive.
        self.assertEqual((seen("01"), seen("06"), successor.driven("08")), (["08", "10", "11"], [], "06"))
        # An advisor joining a group with none sees that group.
        self.assertEqual(self.press((["07"], "05")), "")
        self.assertEqual(self.press((["06"], "05")), "")
        self.assertEqual((self.rail()["06"], seen("06")), (["05", "07"], ["05", "07"]))
        # A group with no advisor puts nobody on a list.
        self.assertEqual(self.press((["06"], ""), (["08"], "07")), "")
        self.assertEqual((seen("01"), seen("06")), (["08", "10", "11"], ["05", "07"]))

    # Guards: a session grouped by itself that no press of mine could take out.
    def test_my_hand_beats_every_group_made_by_itself(self):
        groups.advisor.keep_list("01", ["10"])
        self.launched("08", "05")
        successor.take("05", ["08"])
        self.assertEqual(self.rail(), {"10": ["01", "11", "12"], "05": ["08"], "07": []})
        # Out: each stays out, its drive and list untouched.
        self.assertEqual(self.press((["08"], ""), (["01"], "")), "")
        self.assertEqual(self.rail(), {"01": [], "05": [], "07": [], "08": [], "10": ["11", "12"]})
        self.assertEqual(successor.driven("08"), "05")
        # Elsewhere: it stays where I put it.
        self.assertEqual(self.press((["08"], "07")), "")
        self.assertEqual(self.rail()["07"], ["08"])
        self.assertEqual(self.rail()["05"], [])
        # Back: a driven session, and a whole team, its stopped session too.
        self.assertEqual(self.press((["08"], "05"), (["10", "11", "12"], "01")), "")
        self.assertEqual(self.rail(), {"10": ["01", "11", "12"], "05": ["08"], "07": []})

    # Why each group stands follows what is true now, so nobody keeps it up.
    def test_each_group_says_why_it_stands_now(self):
        why = lambda: (self.rail(), groups.world()["why"])[1]
        self.assertEqual(why(), {"01": "No session in it yet", "10": "No session in it yet"})
        groups.advisor.keep_list("01", ["10"])
        for nn in ("07", "08"):
            self.launched(nn, "05")
        successor.take("05", ["07", "08"])
        self.assertEqual(why(), {"10": "Advises team 10", "05": "05 launched 07 and 08"})
        # Two sessions alone start a group, and its advisor changing changes its line.
        self.assertEqual(self.press((["07"], ""), (["08"], "")), "")
        self.assertEqual(self.press((["08"], "07")), "")
        groups.advisor.keep_list("01", [])
        self.assertEqual(why(), {"01": "No session in it yet", "10": "No session in it yet", "07": "Grouped by you"})

    # Guards: a group ending as the one session holding it stopped.
    def test_a_group_i_made_lasts_while_two_of_its_sessions_run(self):
        self.assertEqual(self.press((["07"], "05"), (["08"], "05")), "")
        self.assertEqual(self.rail()["05"], ["07", "08"])
        for stops, left in (("05", {"07": ["08"]}), ("07", {"08": []})):
            del self.w.held[stops]
            shutil.rmtree(registry.folder(stops))
            rail = self.rail()
            self.assertEqual({h: rail[h] for h in left}, left)

    def test_a_move_that_cannot_be_is_refused_and_changes_nothing(self):
        before = self.rail()
        for moves, why in ((((["07"], ""),), "Session 07 sits in no group."),
                           (((["10", "11", "12"], ""),), "Session 10 sits in no group."),
                           (((["11"], "01"),), "Team 10 moves whole, its lead and every session."),
                           (((["07"], "99"),), "Session 99 left the rail."),
                           (((["07"], "08"), (["07"], "01")), "Session 07 moves twice."),
                           (((["07"], "08"), (["08"], "01")), "Session 08 moves too, so none can join it.")):
            with self.subTest(why=why):
                self.assertEqual(self.press(*moves), f"{why} Nothing changed.")
        self.assertEqual(self.rail(), before)


if __name__ == "__main__":
    unittest.main()
