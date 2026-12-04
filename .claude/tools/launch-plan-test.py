#!/usr/bin/env python3
"""Check what a launch never moves, closes, types into or overwrites,
without opening or moving real sessions."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "launch-page.py")
spec = importlib.util.spec_from_file_location("launch_page_test", path)
page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(page)
schedule_spec = importlib.util.spec_from_file_location("schedule_test", os.path.join(os.path.dirname(path), "schedule.py"))
schedule = importlib.util.module_from_spec(schedule_spec)
schedule_spec.loader.exec_module(schedule)
# No test touches a real page's file or launch log. This folder holds neither.
NOWHERE = os.path.join(tempfile.mkdtemp(), "none")
page.path = page.launch.path = lambda nn: os.path.join(NOWHERE, nn, "launch.json")
# Nor holds a real page's launch lock.
page.launch.held_at = lambda nn: os.path.join(NOWHERE, "launches", f"{nn}.lock")
# Nor takes a turn from my real account order.
page.accounts.take = lambda: page.accounts.FALLBACK

ROWS = [{"uid": 1, "n": "02", "win": "L:w", "tab": "L:t", "status": "booting"}]
TREE = [{"window": "w", "tabs": [{"tab": "t", "root": {"pane": "live"}}]}]
MOVE = {"win": "L:w", "tab": "L:t", "source": "p:live", "anchor": "r:1", "side": "right"}
SHAPE = {"win": "L:w", "tab": "L:t", "root": {"split": "columns", "children": [
    {"ref": "r:1"}, {"ref": "p:live"}]}}
OPENED = [{"window": "w", "tabs": [{"tab": "t", "root": {"split": "columns", "children": [
    {"pane": "new"}, {"pane": "live"}]}}]}]


class PlanTest(unittest.TestCase):
    # Guards: a fire the drive makes on its own moving my existing panes
    def test_scheduled_fire_never_applies_planned_moves(self):
        lp = SimpleNamespace(moves=lambda _nn: [MOVE])
        with patch.object(schedule, "unschedule"), patch.object(schedule, "press") as press:
            lines, success = schedule.fire("01", lp)
            self.assertFalse(success)
            self.assertIn("your press of Launch", lines[0])
            press.assert_not_called()

    # Guards: a save overwriting the rows of a launch that is booting
    def test_a_press_that_saves_nothing_answers_its_refusal(self):
        with patch.object(page, "save") as save, patch.object(page, "load", return_value=ROWS):
            self.assertEqual(page.take_for("01", [""])({"act": ["save"], "rows": ["[]"]}),
                             "A launch is booting on this page, so nothing was saved.")
            save.assert_not_called()

    # Guards: a launch with a fault, such as a seat already held, opening panes anyway
    def test_a_refused_launch_answers_the_banner_words(self):
        banner = [""]
        with patch.object(page, "save"), patch.object(page, "load", return_value=[]), \
                patch.object(page, "placed"), patch.object(page, "scheduled", return_value=""), \
                patch.object(page.launch, "problems", return_value=["Row 1 has no number."]), \
                patch.dict(page.KEPT, {"01": (TREE, "", [])}), patch.object(page.launch, "begin") as thread:
            said = page.take_for("01", banner)({"act": ["launch"], "rows": [json.dumps([{"uid": 1}])], "seen": ["[1]"]})
        self.assertEqual(said, "Nothing launched. Row 1 has no number.")
        self.assertEqual(banner[0], said)
        thread.assert_not_called()

    def run_plan(self, succeeds):
        events = []
        def place(*_):
            events.append("open")
            return "new"
        def arrange(spec):
            events.append(("arrange", spec))
            return succeeds
        def close(pane):
            events.append(("close", pane))
            return True
        def mark(_nn, _uid, status):
            events.append(("status", status))
        def start(*_):
            events.append("start")
        with patch.object(page.launch, "load", return_value=ROWS), patch.object(page.launch, "moves", return_value=[MOVE]), \
                patch.object(page.launch, "layouts", return_value=[SHAPE]), patch.object(page.iterm, "tree", side_effect=[TREE, OPENED, OPENED]), \
                patch.object(page.launch, "launcher", return_value=""), patch.object(page.launch, "place", side_effect=place), \
                patch.object(page.iterm, "apply_layout", side_effect=arrange), patch.object(page.iterm, "close", side_effect=close), \
                patch.object(page.registry, "release"), patch.object(page.launch, "save"), \
                patch.object(page.launch, "mark", side_effect=mark), patch.object(page.launch, "start", side_effect=start), \
                patch.object(page.launch, "follow"):
            page.go("00")
        return events

    # Guards: a failed pane move closing a pane that was already running
    def test_failed_move_closes_only_new_unstarted_panes(self):
        events = self.run_plan(False)
        self.assertEqual(events[0], "open")
        self.assertEqual(events[1][0], "arrange")
        self.assertEqual(events[2], ("close", "new"))
        self.assertNotIn("start", events)
        self.assertTrue(events[3][1].startswith("failed: arrangement"))


class CloneTest(unittest.TestCase):
    """Row 91 clones session 01, whose record says account 2, session id 34c5-abcd."""

    ROW = {"uid": 1, "n": "91", "name": "Site walker", "message": "/clone-session", "account": "3",
           "model": "sonnet", "effort": "low"}
    PROJECT = "-Users-me-Projects-my-project"

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.folders = {a: os.path.join(self.root, f"acct{a}") for a in ("2", "3")}
        self.src = os.path.join(self.folders["2"], "projects", self.PROJECT, "34c5-abcd.jsonl")
        os.makedirs(os.path.dirname(self.src))
        with open(self.src, "w") as f:
            f.write('{"type": "user"}\n')
        os.makedirs(os.path.join(self.root, "sessions", "01"))
        with open(os.path.join(self.root, "sessions", "01", "record.json"), "w") as f:
            json.dump({"session_id": "34c5-abcd", "account": "2", "transcript": self.src}, f)
        folder = lambda nn: os.path.join(self.root, "sessions", f"{int(nn):02d}")
        self.patch = patch.object(page.launch.registry, "folder", side_effect=folder)
        self.patch.start()
        # Accounts 2 and 3 are the test's own, never this Mac's list.
        self.known = patch.dict(page.launch.panes.CONFIG,
                                {a: f"CLAUDE_CONFIG_DIR={f} " for a, f in self.folders.items()})
        self.known.start()

    def tearDown(self):
        self.known.stop()
        self.patch.stop()

    # Guards: a clone resuming unforked, writing into the original session's conversation
    def test_a_clone_row_resumes_its_target_forked(self):
        line = page.launch.line({**self.ROW, "clone": "01"})
        self.assertTrue(line.endswith(" --resume 34c5-abcd --fork-session"), line)
        self.assertIn('"/0-session-start 91 Site walker" --model', line)

    # Guards: a clone on another account moving or changing the original conversation file
    def test_another_accounts_clone_copies_its_transcript_and_keeps_the_original(self):
        target = page.launch.cloned("01")
        got = page.launch.carry(target, "3", self.folders)
        dest = os.path.join(self.folders["3"], "projects", self.PROJECT, "34c5-abcd.jsonl")
        self.assertEqual(got, dest)
        with open(dest) as a, open(self.src) as b:
            self.assertEqual((a.read(), b.read()), ('{"type": "user"}\n', '{"type": "user"}\n'))
        self.assertEqual(page.launch.carry(target, "2", self.folders), self.src)
        self.assertEqual(os.listdir(os.path.dirname(dest)), ["34c5-abcd.jsonl"])


class PillTest(unittest.TestCase):
    """A batch drafted on my page: a pill I never pressed follows System until launch, and my press is final."""

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.file = os.path.join(self.folder, "launch.json")
        self.turns = iter(["1", "2", "3", "4"] * 10)
        self.taken = []
        def take():
            self.taken.append(next(self.turns))
            return self.taken[-1]
        for p in (patch.object(page.launch, "path", return_value=self.file),
                  patch.object(page.accounts, "take", side_effect=take),
                  patch.object(page.launch, "default", return_value={"model": "claude-opus-5-5", "effort": "medium"}),
                  patch.object(page, "placed"), patch.object(page, "scheduled", return_value="")):
            p.start()
            self.addCleanup(p.stop)

    def press(self, rows, seen=None):
        said = page.take_for("77", [""])({"act": ["save"], "rows": [json.dumps(rows)],
                                          "seen": [json.dumps(seen or [r["uid"] for r in rows])]})
        self.assertEqual(said, "")
        return page.load("77")

    # Guards: a later save clearing the account or effort I pressed on a row
    def test_my_pill_stays_as_i_set_it_and_the_rest_follow_system(self):
        rows = self.press([{"uid": u, "name": f"row {u}", "message": "Go."} for u in range(1, 11)])
        self.assertEqual([r.get("account") for r in rows], [None] * 10)
        rows[6].update(account="1", effort="low")
        rows = self.press(rows)
        # The page saves a row it never saw pressed: my press stays.
        rows = self.press([{k: v for k, v in r.items() if k != "account"} if r["uid"] == 7 else r for r in rows])
        self.assertEqual((rows[6]["account"], rows[6]["effort"]), ("1", "low"))
        self.assertEqual([r.get("account") for r in rows if r["uid"] != 7], [None] * 9)
        self.assertEqual(self.taken, [])
        # At launch, a row I never pressed takes System's as it stands then.
        with patch.object(page.launch, "default", return_value={"model": "claude-sonnet-5-5", "effort": "high"}):
            self.assertIn("--effort high", page.launch.line({**rows[0], "account": "1"}))
            self.assertIn("--effort low", page.launch.line(rows[6]))


class LostLineTest(unittest.TestCase):
    """A boot line is typed again only into a pane where no Claude runs."""

    def arrive(self, programs):
        row = {"n": "99", "name": "t"}
        with patch.object(page.launch.hear, "until", return_value=False), \
                patch.object(page.launch.registry, "entries", return_value={}), \
                patch.object(page.launch.registry, "watched", return_value=[]), \
                patch.object(page.launch, "STARTED", 0), patch.object(page.launch.registry, "CLAIM", 0.2), \
                patch.object(page.launch, "line", return_value="boot"), \
                patch.object(page.launch.panes, "settle"), \
                patch.object(page.launch.panes, "programs", side_effect=programs), \
                patch.object(page.launch.panes, "say", return_value=True) as say:
            got = page.launch.arrive(row, "p")
        return got, row, say.call_count

    # Guards: a boot line typed again into a pane where Claude already runs, read as my words
    def test_claude_running_is_left_to_claim(self):
        got, row, typed = self.arrive(lambda _pane: ["claude /0-session-start 99 t --model m"])
        self.assertFalse(got)
        self.assertEqual(typed, 0)
        self.assertEqual(row["why"], "99 never claimed its number.")

    # Guards: 3 December, seat 33's launch line read as mine: a launch keeps its first message as its launcher's
    def test_a_launchs_first_message_is_kept_as_its_launchers(self):
        for by, kept in (("30", "30"), ("", "launch")):
            with self.subTest(by), tempfile.TemporaryDirectory() as root:
                work = os.path.join(root, "sessions")
                os.makedirs(os.path.join(work, "99"))
                rec = {"number": "99", "title": "99-t", "session_id": "sid-99"}
                with open(os.path.join(work, "99", "record.json"), "w") as f:
                    json.dump(rec, f)
                with patch.object(page.launch.registry, "WORK", work), \
                        patch.object(page.launch.registry, "ROOT", root), \
                        patch.object(page.launch.registry, "entries", return_value={"99": rec}), \
                        patch.object(page.launch.registry, "claude_records", return_value={}), \
                        patch.object(page.launch.registry, "pid_of", return_value=1), \
                        patch.object(page.launch.panes, "pane", return_value="p"), \
                        patch.object(page.launch.hear, "until", return_value=True), \
                        patch.object(page.launch.time, "sleep"), \
                        patch.object(page.launch.panes, "say", return_value=True) as say:
                    self.assertTrue(page.launch.arrive({"n": "99", "name": "t", "message": "Read your mission."}, "p", by))
                    self.assertEqual(say.call_args.args, ("p", "Read your mission."))
                    entries = page.launch.typist.into("99")
                self.assertEqual([page.launch.typist.typer(entries, "Read your mission.", "2999")], [kept])


class LaunchAgainTest(unittest.TestCase):
    # Guards: Launch again typing into a pane where another program runs
    def test_only_a_pane_with_nothing_running_is_reused(self):
        with patch.object(page.launch.panes, "terminals", return_value={"p": "/dev/ttys1"}), \
                patch.object(page.launch.panes, "programs", return_value=[]):
            self.assertTrue(page.launch.reusable({"pane": "p"}))
            self.assertFalse(page.launch.reusable({"pane": "gone"}))
            self.assertFalse(page.launch.reusable({}))
        with patch.object(page.launch.panes, "terminals", return_value={"p": "/dev/ttys1"}), \
                patch.object(page.launch.panes, "programs", return_value=["vim"]):
            self.assertFalse(page.launch.reusable({"pane": "p"}))


# One process marking one row of a page's file, 150 times over. With the
# lock of one process alone, two of them lost a mark in one run of three.
MARKER = """
import importlib.util, sys
spec = importlib.util.spec_from_file_location("launch_page_marker", sys.argv[1])
page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(page)
page.path = page.launch.path = lambda nn: sys.argv[2]
# The lock sits on the sessions folder, which a fresh copy of the layer lacks.
page.launch.registry.WORK = page.launch.os.path.dirname(sys.argv[2])
for step in range(150):
    page.mark("77", int(sys.argv[3]), f"step {step}")
"""


class FileTest(unittest.TestCase):
    """The page's file: never written over unread, and never losing a mark."""

    def setUp(self):
        self.file = os.path.join(tempfile.mkdtemp(), "launch.json")
        p = patch.object(page.launch, "path", return_value=self.file)
        p.start()
        self.addCleanup(p.stop)

    # Guards: a page file that cannot be read being written over, its rows lost
    def test_a_file_that_never_reads_shows_no_row_and_is_never_written_over(self):
        with open(self.file, "w") as f:
            f.write('{"rows": [')
        self.assertEqual(page.read("77"), [])
        with self.assertRaises(page.Unreadable):
            page.save("77", [])
        with self.assertRaises(page.Unreadable):
            page.mark("77", 1, None)
        with open(self.file) as f:
            self.assertEqual(f.read(), '{"rows": [')

    # Guards: two processes writing the page's file at once and losing one's change
    def test_four_processes_marking_rows_lose_none(self):
        page.save("77", [{"uid": uid, "name": f"row {uid}"} for uid in (1, 2, 3, 4)])
        four = [subprocess.Popen([sys.executable, "-B", "-c", MARKER, path, self.file, str(uid)]) for uid in (1, 2, 3, 4)]
        self.assertEqual([p.wait(timeout=120) for p in four], [0, 0, 0, 0])
        self.assertEqual([r["status"] for r in page.read("77")], ["step 149"] * 4)


class RunTest(unittest.TestCase):
    """One launch of a page at a time: its lock, held across processes."""

    # Guards: a second launch of one page running beside the first, typing and opening twice
    def test_a_held_lock_refuses_a_second_launch_until_it_is_let_go(self):
        fd = page.launch.claim("78")
        self.assertGreaterEqual(fd, 0)
        self.assertEqual(page.launch.claim("78"), -1)
        held = subprocess.run([sys.executable, "-B", "-c", HOLDS, page.launch.held_at("78")], capture_output=True, text=True)
        self.assertEqual(held.stdout.strip(), "held")
        os.close(fd)
        self.assertFalse(page.launch.running("78"))


# Another process, asking whether a page's launch lock is held.
HOLDS = """
import fcntl, os, sys
fd = os.open(sys.argv[1], os.O_RDWR)
try:
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    print("free")
except OSError:
    print("held")
"""


if __name__ == "__main__":
    unittest.main()
