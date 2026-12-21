#!/usr/bin/env python3
"""Reason: a bug that really happened. Check a stop commits its session's files and only those, and a bare one waits on a red, never on band 00's older code."""

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
# The project itself, where a fix's copy holds the layer alone.
PROJECT = re.sub(r"-fix-\d\d$", "", os.path.dirname(os.path.dirname(HERE)))
SPEC = importlib.util.spec_from_file_location("stop_hook", os.path.join(os.path.dirname(HERE), "hooks", "9-stop.py"))
STOP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STOP)


class Behind(unittest.TestCase):
    """What a stop starts behind it, for code band 00 does not run yet."""

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = work.name
        self.started, self.stopped = [], []
        for where, name, value in (
                (STOP.registry, "ROOT", self.root), (STOP.registry, "number_of", lambda *a: "07"),
                (STOP.registry, "entries", lambda: {}), (STOP.plans, "owners", lambda held: {}),
                (STOP, "copy_ended", lambda nn: ""), (STOP.successor, "saved", lambda nn: ("", False)),
                (STOP, "LOG", os.path.join(self.root, "closes.log")),
                (STOP, "itself", lambda event, saved="": self.stopped.append(saved))):
            p = patch.object(where, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.put(".claude/state/servers/band-00/server.pid", at=1000)

    def put(self, rel: str, at: int) -> None:
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").close()
        os.utime(path, (at, at))

    def stop(self, *wrote: str, at: int = 2000) -> str:
        """The bare stop of a session that wrote WROTE: what it started behind it, or its refusal."""
        for rel in wrote:
            self.put(rel, at)
        self.started.clear()
        self.stopped.clear()
        args = STOP.hook.Words(())
        args.event = {"session_id": "sid-07"}
        out = io.StringIO()
        with patch.object(STOP, "written", lambda nn: set(wrote)), patch.object(STOP.hook, "words", lambda t: args), \
                patch.object(STOP.sys, "argv", ["9-stop.py"]), patch.object(STOP.hook, "answering", "PreToolUse"), \
                patch.object(STOP.subprocess, "Popen", lambda words, **kw: self.started.append(words)), \
                contextlib.redirect_stdout(out):
            try:
                STOP.main()
            except SystemExit:
                pass
        if not self.stopped:
            return "refused: " + out.getvalue()
        return " ".join("restart" if words[-1] == "reband" else "lists" for words in self.started)

    # Guards: a stop refused six times in two days over code band 00 had already reloaded.
    @unittest.skipUnless(os.path.isdir(os.path.join(PROJECT, "code/almanac")), "this project names no band 00 of ours")
    def test_a_stop_goes_through_and_restarts_band_00_only_for_a_file_read_at_its_start(self):
        back = "code/service/backend/"
        for rel, behind in ((back + "src/routes/v1/search.ts", "lists"), (back + "migrations/109-a-table.sql", "lists"),
                            ("code/admin/frontend/src/routes/keys.tsx", "lists"),
                            (STOP.project.DOCS + "page-actions.ts", "lists"),
                            (back + "src/search.test.ts", ""), ("code/prototypes/src/routes/x/g1/v1.tsx", ""),
                            (".claude/tools/x.py", ""), (back + "package.json", "restart"), ("pnpm-lock.yaml", "restart"),
                            (back + "src/subjects/declines/sample-photo.jpg", "restart"),
                            (STOP.project.DOCS + "vite.config.ts", "restart")):
            self.assertEqual(self.stop(rel), behind, rel)
            # Band 00 started after the save: it runs it already.
            self.assertEqual(self.stop(rel, at=500), "", rel)
        self.assertEqual(self.stop(back + "package.json", back + "src/app.ts"), "restart")
        self.assertIn(f"`{back}package.json`", self.stopped[0])

    # Guards: a docs file joining its Vite settings, read once at start, and named nowhere.
    @unittest.skipUnless(STOP.project.DOCS and os.path.isdir(os.path.join(PROJECT, STOP.project.DOCS)), "this project holds no docs site")
    def test_each_docs_file_its_vite_settings_alone_read_is_named(self):
        docs = os.path.join(PROJECT, STOP.project.DOCS)

        def tree(rel: str, seen: set) -> set:
            if rel not in seen and os.path.isfile(os.path.join(docs, rel)):
                seen.add(rel)
                with open(os.path.join(docs, rel)) as f:
                    for name in re.findall(r'(?:from|import)\s*"\./([^"?]+)', f.read()):
                        tree(name, seen)
            return seen
        alone = tree("vite.config.ts", set()) - tree("zudoku.config.ts", set())
        self.assertIn("api-markdown.ts", alone)
        self.assertEqual([f for f in sorted(alone) if not STOP.AT_START.match(STOP.project.DOCS + f)], [])


class Refused(unittest.TestCase):
    # Guards: my typed stop refused on a Biome red, shown to me alone, so the session sat idle.
    def said(self, answering: str) -> dict:
        out = io.StringIO()
        with patch.object(STOP.hook, "answering", answering), contextlib.redirect_stdout(out), \
                self.assertRaises(SystemExit):
            STOP.refuse("Red: `a.css`.")
        return json.loads(out.getvalue())

    def test_a_typed_stop_refused_reaches_the_session_to_fix(self):
        got = self.said("UserPromptSubmit")
        self.assertNotIn("decision", got)
        told = got["hookSpecificOutput"]["additionalContext"]
        self.assertIn("`a.css`", told)
        self.assertIn("call the Skill tool with `9-stop` again", told)
        self.assertEqual(self.said("PreToolUse")["hookSpecificOutput"]["permissionDecision"], "deny")


class OffTree(unittest.TestCase):
    # Guards: pictures saved under walk/ off the ruled tree, found by nobody.
    def test_a_stop_lists_each_picture_off_the_tree_and_none_on_it(self):
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top, True)
        for rel in ("walk/ours/docs/read-the-docs/01-home-mac-en.png", "walk/area/section/journey/1-home.png"):
            os.makedirs(os.path.dirname(os.path.join(top, "07", rel)), exist_ok=True)
            open(os.path.join(top, "07", rel), "w").close()
        with patch.object(STOP.registry, "folder", lambda nn: os.path.join(top, nn)):
            told = STOP.off_tree("07")
            self.assertIn("walk/area/section/journey/1-home.png", told)
            self.assertNotIn("01-home-mac-en.png", told)
            self.assertEqual(STOP.off_tree("08"), "")


class Taken(unittest.TestCase):
    # Guards: a stop naming five folders refused, then typed bare, and 37 files gone with the session's folder.
    def test_a_stop_takes_the_files_it_names_first_and_stops_nothing_when_it_cannot(self):
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top, True)
        work = os.path.join(top, "sessions")
        for rel in ("22/record.json", "22/briefs/one.md", "22/waves/wave-1.md", "22/report.md", "30/record.json"):
            os.makedirs(os.path.dirname(os.path.join(work, rel)), exist_ok=True)
            with open(os.path.join(work, rel), "w") as f:
                f.write("{}\n")
        ended = []

        def stop(*words: str) -> str:
            args = STOP.hook.Words(words)
            args.event = {"session_id": "sid-30"}
            out = io.StringIO()
            with patch.object(STOP.hook, "words", lambda t: args), patch.object(STOP.sys, "argv", ["9-stop.py"]), \
                    patch.object(STOP.hook, "answering", "PreToolUse"), contextlib.redirect_stdout(out), \
                    self.assertRaises(SystemExit):
                STOP.main()
            return out.getvalue()
        with patch.object(STOP.registry, "WORK", work), patch.object(STOP.registry, "ROOT", top), \
                patch.object(STOP.registry, "number_of", lambda *a: "30"), \
                patch.object(STOP.registry, "entries", lambda: {"22": {"title": "22-old"}}), \
                patch.object(STOP.registry, "pid_of", lambda rec: 0), \
                patch.object(STOP.registry, "end", lambda nn, sid: ended.append(nn)), \
                patch.object(STOP.plans, "owners", lambda h: {}), patch.object(STOP.successor, "driven", lambda nn, h: ""), \
                patch.object(STOP.successor, "saved", lambda nn: ("", False)), patch.object(STOP.ports, "gone"), \
                patch.object(STOP.panes, "pane", lambda rec: ""), patch.object(STOP.drive.transcripts, "copy", lambda *a: []):
            for words, why in ((("22", "briefs/"), "keep briefs/ waves/"), (("22", "keep", "gone/"), "`gone` is not in its folder"),
                               (("22", "keep"), "Nothing to take"), (("22", "23", "keep", "briefs"), "one session at a time")):
                said = stop(*words)
                self.assertIn(why, said)
                self.assertIn("Nothing stopped.", said)
            self.assertEqual(ended, [])
            taken = os.path.join(work, "30", "reports", "22-old")
            self.assertIn("successfully ended", stop("22", "keep", "briefs/,", "`waves`"))
            for rel in ("briefs/one.md", "waves/wave-1.md", "report.md"):
                self.assertTrue(os.path.isfile(os.path.join(taken, rel)), rel)
            shutil.rmtree(taken)
            stop("22", "keep", "all")
            self.assertTrue(os.path.isfile(os.path.join(taken, "briefs/one.md")))
            self.assertFalse(os.path.exists(os.path.join(taken, "record.json")))
        self.assertEqual(ended, ["22", "22"])


class Slow(unittest.TestCase):
    # Guards: a stopped session whose /exit sat unsent kept running, and its seat was taken again.
    def test_a_claude_still_running_after_the_wait_is_ended(self):
        with patch.object(STOP.ports, "gone", side_effect=[False, True]) as gone, \
                patch.object(STOP.ports, "end") as end, patch.object(STOP.iterm, "close", return_value=True), \
                patch.object(STOP.panes, "ids", return_value=set()), patch.object(STOP, "note") as note:
            STOP.after(4242, "pane-1", "07")
        end.assert_called_once_with(4242)
        self.assertEqual([c.args[1] for c in gone.call_args_list], [STOP.WAIT, STOP.GONE])
        self.assertIn("ended", note.call_args.args[2])


class Saves(unittest.TestCase):
    """A stop's own save, run by the real 8-ship.py in a made-up project: two seats, 07 and 08, and a file of nobody's."""

    def setUp(self):
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top, True)
        self.root = os.path.join(os.path.realpath(top), "project")
        for part in ("hooks", "lib", "pages"):
            shutil.copytree(os.path.join(os.path.dirname(HERE), part), os.path.join(self.root, ".claude", part),
                            ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
        self.put(".claude/project.json", '{"branch": "work"}\n')
        self.put(".gitignore", ".claude/state/\n__pycache__/\n")
        self.put("src/kept.py", "x = 0\n")
        self.git("init", "-q", "-b", "work")
        self.git("config", "user.name", "Member 1")
        self.git("config", "user.email", "stop-test@example.invalid")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "First")
        self.ship = os.path.join(self.root, ".claude", "hooks", "8-ship.py")
        self.held = {nn: self.seat(nn) for nn in ("07", "08")}
        self.stops = []
        for where, name, value in (
                (STOP.successor, "SHIP", self.ship), (STOP.registry, "number_of", lambda *a: "07"),
                (STOP, "behind", lambda wrote: ([], "")), (STOP, "copy_ended", lambda nn: ""),
                (STOP, "itself", lambda event, saved="": self.stops.append(saved))):
            p = patch.object(where, name, value)
            p.start()
            self.addCleanup(p.stop)

    def git(self, *args: str) -> str:
        # Each commit made here comes before the sessions' writes, as wrote() stamps them.
        return subprocess.run(["git", "-C", self.root, *args], capture_output=True, text=True, check=True,
                              env={**os.environ, "GIT_COMMITTER_DATE": "2026-12-01T00:00:00Z"}).stdout

    def put(self, rel: str, text: str) -> None:
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def seat(self, nn: str) -> dict:
        rec = {"number": nn, "session_id": f"sid-{nn}", "transcript": os.path.join(self.root, "..", f"sid-{nn}.jsonl")}
        self.put(f".claude/state/sessions/{nn}/record.json", json.dumps(rec))
        open(rec["transcript"], "w").close()
        return rec

    def wrote(self, nn: str, rel: str, text: str = "x = 1\n") -> None:
        """Session NN writes REL, its transcript saying so."""
        self.put(rel, text)
        with open(self.held[nn]["transcript"], "a") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": "2026-12-04T20:00:00Z", "message": {"content": [{
                "type": "tool_use", "id": "t", "name": "Write",
                "input": {"file_path": os.path.join(self.root, rel)}}]}}) + "\n")

    def stop(self, *words: str) -> str:
        """The hook, a session calling its own stop; what a refusal says, or ""."""
        args = STOP.hook.Words(words)
        args.event = {"session_id": "sid-07", "transcript_path": self.held["07"]["transcript"]}
        out = io.StringIO()
        with patch.object(STOP.hook, "words", lambda trigger: args), patch.object(STOP.sys, "argv", ["9-stop.py"]), \
                patch.object(STOP.hook, "answering", "PreToolUse"), contextlib.redirect_stdout(out):
            try:
                STOP.main()
            except SystemExit:
                pass
        return json.loads(out.getvalue())["hookSpecificOutput"]["permissionDecisionReason"] if out.getvalue() else ""

    def saved(self, at: str = "HEAD") -> list:
        return self.git("show", "--name-only", "--format=", at).split()

    # Guards: a stop leaving its session's files unsaved, or carrying a running neighbour's half-done ones.
    def test_a_stop_commits_its_sessions_files_and_only_those(self):
        self.wrote("07", "src/mine.py")
        self.wrote("07", "src/kept.py", "x = 2\n")
        self.wrote("08", "src/theirs.py")
        self.git("add", "src/theirs.py")
        self.put("src/nobody.py", "x = 1\n")
        self.assertEqual(self.stop(), "")
        self.assertEqual(self.stops, ["2 paths successfully committed to work."])
        self.assertEqual(self.saved(), ["src/kept.py", "src/mine.py"])
        self.assertEqual(self.git("status", "--porcelain").splitlines(), ["A  src/theirs.py", "?? src/nobody.py"])
        # Nothing of its own left: the stop goes, committing nothing.
        before = self.git("rev-parse", "HEAD")
        self.assertEqual((self.stop("now"), self.stops[-1], self.git("rev-parse", "HEAD")), ("", "", before))
        # Guards: a finished session waiting on four others, its own lines in their files committed long before.
        self.wrote("08", "src/mine.py", "x = 3\n")
        self.wrote("07", "src/more.py")
        self.assertEqual((self.stop(), self.saved()), ("", ["src/more.py"]))
        self.assertIn(" M src/mine.py", self.git("status", "--porcelain").splitlines())

    # Guards: a closed mission's decision files left on disk, its commands naming a flow and never the file.
    @unittest.skipUnless(os.path.isfile(os.path.join(PROJECT, "code/almanac/tools/decision.ts")), "this project holds no almanac")
    def test_a_stop_commits_what_its_session_wrote_through_the_decision_tool(self):
        for rel in ("code/almanac/tools", "code/almanac/src/flow.ts", "code/checks/names-check.ts", "code/checks/wrote.ts", "code/checks/names"):
            real, to = os.path.join(PROJECT, rel), os.path.join(self.root, rel)
            os.makedirs(os.path.dirname(to), exist_ok=True)
            (shutil.copytree if os.path.isdir(real) else shutil.copy)(real, to)
        os.symlink(os.path.join(PROJECT, "node_modules"), os.path.join(self.root, "node_modules"))
        self.put(".gitignore", ".claude/state/\n__pycache__/\nnode_modules\n")
        flow = "code/almanac/flows/M1-a-group/{}-a-flow.json"
        for key in ("33", "36"):
            self.put(flow.format(key), json.dumps({"flow": key, "title": "A flow", "waits": []}, indent=2) + "\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "Two flows")
        for nn, key in (("07", "33"), ("08", "36")):
            ran = f'node code/almanac/tools/decision.ts ask {key} "Does it hold?"'
            subprocess.run(ran, shell=True, cwd=self.root, check=True, capture_output=True,
                           env={**os.environ, "CLAUDE_CODE_SESSION_ID": f"sid-{nn}"})
            with open(self.held[nn]["transcript"], "a") as f:
                f.write(json.dumps({"type": "assistant", "timestamp": "2026-12-04T20:00:00Z", "message": {"content": [
                    {"type": "tool_use", "id": "t", "name": "Bash", "input": {"command": ran}}]}}) + "\n")
        self.assertEqual(self.stop(), "")
        self.assertEqual(self.saved(), [flow.format("33")])
        self.assertEqual(self.git("status", "--porcelain").splitlines(), [f" M {flow.format('36')}"])

    # Guards: a stop held by the almanac's publish; two publishes at once on one branch; a commit's files never published.
    def test_a_stop_never_waits_for_its_publish(self):
        published = os.path.join(self.root, ".claude", "state", "published")
        self.put(".claude/project.json", json.dumps({
            "branch": "work", "hooks": {"AfterShip": [{"file": "slow.py", "timeout": 20}]}}))
        self.put("slow.py", "import json, sys, time\n"
                            "e = json.load(sys.stdin)\n"
                            f"say = lambda x: open({published!r}, 'a').write(f\"{{x}} {{e['commit']}} {{e['paths']}}\\n\")\n"
                            "say('starts')\ntime.sleep(2)\nsay('ends')\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "A slow publish")
        told = []
        for name in ("src/one.py", "src/two.py"):
            self.wrote("07", name)
            self.assertEqual(self.stop(), "")
            commit = self.git("rev-parse", "HEAD").strip()
            told += [f"{x} {commit} ['{name}']" for x in ("starts", "ends")]

        def lines() -> list:
            if not os.path.isfile(published):
                return []
            with open(published) as f:
                return f.read().splitlines()
        self.assertLess(len([x for x in lines() if x.startswith("ends")]), 2)
        until = time.monotonic() + 15
        while time.monotonic() < until and len(lines()) < 4:
            time.sleep(0.1)
        self.assertEqual(lines(), told)

    # Guards: a session ended with a red file of its own, nobody left to fix it.
    def test_a_red_file_holds_the_stop_until_fixed_but_never_nows_or_a_gone_sessions(self):
        self.wrote("07", "src/long.py", '"""Line one.\n\nLine two."""\n')
        first = self.git("rev-parse", "HEAD")
        said = self.stop()
        self.assertIn("src/long.py, line 1: the opening runs 3 lines", said)
        self.assertIn("Then /9-stop again.", said)
        self.assertEqual((self.stops, self.git("rev-parse", "HEAD")), ([], first))
        self.assertEqual(self.stop("now"), "")
        self.assertIn("Nothing was saved.", self.stops[0])
        ended = []
        with patch.object(STOP.registry, "entries", lambda: self.held), patch.object(STOP.plans, "owners", lambda h: {}), \
                patch.object(STOP.successor, "driven", lambda nn, h: ""), patch.object(STOP.panes, "pane", lambda r: ""), \
                patch.object(STOP.drive, "keep", lambda *a: []), patch.object(STOP.ports, "end"), \
                patch.object(STOP.ports, "gone"), \
                patch.object(STOP.registry, "end", lambda nn, sid: ended.append(nn)), \
                patch.object(STOP.registry, "pid_of", lambda rec: 4242) as _:
            self.assertIn("Refused 07: its files are not all saved, so it still runs.", STOP.others(["07"], "09"))
            self.assertEqual(ended, [])
            with patch.object(STOP.registry, "pid_of", lambda rec: 0):
                self.assertIn("Nothing was saved.", STOP.others(["07"], "09"))
            self.assertEqual(ended, ["07"])
            # Fixed, `/9-stop 07` commits it, then ends it.
            self.wrote("07", "src/long.py", '"""Line one."""\n')
            self.assertIn("1 path successfully committed to work.", STOP.others(["07"], "09"))
        self.assertEqual((ended, self.saved()), (["07", "07"], ["src/long.py"]))

    # Guards: two saves at once on git's one index, one answering "Commit refused: no changes added to commit".
    def test_two_stops_at_once_each_commit_their_own(self):
        for nn in ("07", "08"):
            for n in range(20):
                self.wrote(nn, f"src/s{nn}-{n}.py")
        runs = [subprocess.Popen([sys.executable, self.ship, "own", nn], stdout=subprocess.PIPE, text=True)
                for nn in ("07", "08")]
        for r in runs:
            self.assertEqual((r.communicate()[0].strip(), r.returncode), ("20 paths successfully committed to work.", 0))
        for at in ("HEAD", "HEAD~1"):
            names = self.saved(at)
            self.assertEqual((len(names), len({x[:7] for x in names})), (20, 1), names)


if __name__ == "__main__":
    unittest.main()
