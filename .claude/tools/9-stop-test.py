#!/usr/bin/env python3
"""Reason: a bug that really happened. Check a stop commits its session's files and only those, and a bare one waits on a red, never on band 00's older code."""

import contextlib
import fcntl
import importlib.util
import io
import json
import os
import re
import secrets
import shutil
import string
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
# The project itself, where a fix's copy holds the layer alone.
PROJECT = re.sub(r"-fix-\d\d$", "", os.path.dirname(os.path.dirname(HERE)))
SPEC = importlib.util.spec_from_file_location("stop_hook", os.path.join(os.path.dirname(HERE), "hooks", "9-stop.py"))
STOP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STOP)


def ship_works(nn: str) -> str:
    """What a save says of session NN at work."""
    return f"Session {nn} works: its files wait for its own stop."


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
        self.put("code/kept.ts", "export const kept = 1;\n")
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
        for rel in ("code/almanac/tools", "code/almanac/src", "code/almanac/policy", "code/almanac/open",
                    "code/checks/names-check.ts", "code/checks/wrote.ts", "code/checks/names"):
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
        skill = ".claude/skills/x/SKILL.md"
        self.wrote("07", skill, "word " * 2001)
        first = self.git("rev-parse", "HEAD")
        said = self.stop()
        self.assertIn(f"{skill} holds 2001 words, past its ceiling of 2000", said)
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
            self.wrote("07", skill, "word\n")
            self.assertIn("1 path successfully committed to work.", STOP.others(["07"], "09"))
        self.assertEqual((ended, self.saved()), (["07", "07"], [skill]))

    def together(self, *words: str, busy: tuple = (), driven: tuple = ()) -> tuple:
        """Session 09 types /9-stop WORDS, each seat running, BUSY at work, DRIVEN its own: (what it says, who ended)."""
        home, live = os.path.join(self.root, "..", "home"), {}
        for nn in self.held:
            at = os.path.join(home, ".claude", "sessions", f"{nn}.json")
            os.makedirs(os.path.dirname(at), exist_ok=True)
            live[f"sid-{nn}"] = {"sessionId": f"sid-{nn}", "pid": os.getpid(), "status": "busy" if nn in busy else "idle"}
            with open(at, "w") as f:
                json.dump(live[f"sid-{nn}"], f)
        ended, closed = [], os.path.join(self.root, "..", "closed")
        close = os.path.join(self.root, "..", "close.py")
        with open(close, "w") as f:
            f.write(f"import sys\nif '--dry' in sys.argv: sys.exit(0)\nopen({closed!r}, 'a').write(sys.argv[2] + '\\n')\nprint('Session', sys.argv[2], 'stopped.')\n")
        open(closed, "w").close()
        with patch.dict(os.environ, {"HOME": home}), patch.object(STOP, "CLOSE", close), \
                patch.object(STOP.registry, "entries", lambda: self.held), patch.object(STOP.plans, "owners", lambda h: {}), \
                patch.object(STOP.successor, "driven", lambda nn, h: "09" if nn in driven else ""), \
                patch.object(STOP.panes, "pane", lambda r: ""), patch.object(STOP.follow, "release"), \
                patch.object(STOP.drive, "keep", lambda *a: []), patch.object(STOP.ports, "end"), \
                patch.object(STOP.ports, "gone"), patch.object(STOP.registry, "pid_of", lambda rec: 4242), \
                patch.object(STOP.registry, "claude_records", lambda: live), \
                patch.object(STOP.registry, "number_of", lambda *a: "09"), \
                patch.object(STOP.registry, "end", lambda nn, sid: ended.append(nn)):
            said = self.stop(*words)
        with open(closed) as f:
            return said, sorted(ended + f.read().split())

    def stands(self) -> tuple:
        """All a save would move: the last commit, what is staged, what is changed, and git's own objects."""
        return (self.git("rev-parse", "HEAD"), self.git("diff", "--cached", "--name-only"),
                self.git("status", "--porcelain"), self.git("count-objects"))

    def alike(self, *words: str, busy: tuple = ()) -> tuple:
        """/9-stop WORDS read dry, then for real, each refusing or going alike: (what each says, who ended)."""
        before = self.stands()
        dry, ended = self.together("dry", *words, busy=busy)
        self.assertIn("Dry reading: nothing was saved, nobody ended.", dry)
        self.assertEqual((ended, self.stands()), ([], before), dry)
        said, ended = self.together(*words, busy=busy)
        self.assertEqual("would be refused now" in dry, said.startswith("Refused"), f"{dry}\n---\n{said}")
        self.assertEqual("would go now" in dry, "successfully committed" in said, f"{dry}\n---\n{said}")
        return dry, said, ended

    def stage(self) -> None:
        """Sessions 07 and 08, finished, and 16, resting: each one's code imports the next one's."""
        self.held["16"] = self.seat("16")
        self.wrote("07", "code/a.ts", 'import { b } from "./b.ts";\n')
        self.wrote("08", "code/b.ts", 'import { c } from "./c.ts";\n')
        self.wrote("16", "code/c.ts", 'import { a } from "./a.ts";\n')
        self.wrote("16", "code/own.ts", "export const own = 1;\n")

    def circle(self) -> None:
        """Sessions 07 and 08 each write a file the other's code imports."""
        self.wrote("07", "code/a.ts", 'import { b } from "./b.ts";\n')
        self.wrote("08", "code/b.ts", 'import { c } from "./c.ts";\n')
        self.wrote("07", "code/c.ts", "export const c = 1;\n")

    # Guards: two finished sessions, each refused for the other's file, that never closed.
    def test_idle_sessions_whose_files_need_each_other_are_saved_in_one_commit_then_ended(self):
        remote = os.path.join(self.root, "..", "remote.git")
        self.git("init", "-q", "--bare", remote)
        self.git("remote", "add", "origin", remote)
        self.git("push", "-q", "-u", "origin", "work")
        self.circle()
        for nn in ("07", "08"):
            said, ended = self.together(nn)
            self.assertIn(f"Refused {nn}: its files are not all saved", said)
            self.assertEqual(ended, [])
        said, ended = self.together("07", "08", driven=("07",))
        self.assertIn("3 paths successfully committed to work.", said)
        self.assertEqual(ended, ["07", "08"])
        self.assertEqual(self.saved(), ["code/a.ts", "code/b.ts", "code/c.ts"])
        self.assertEqual(self.git("rev-list", "--count", "origin/work..HEAD").strip(), "1")
        self.assertEqual(self.git("ls-remote", "origin", "refs/heads/work").split()[0],
                         self.git("rev-parse", "HEAD~1").strip())

    # Guards: a working session's half-done file taken by a stop of others; a stop of several that ends some of them.
    def test_a_working_sessions_file_or_one_red_refuses_the_whole_stop(self):
        first = self.git("rev-parse", "HEAD")
        self.held["16"] = self.seat("16")

        def refused(*names: str, busy: tuple = ("16",)) -> None:
            said, ended = self.together("07", "08", busy=busy, driven=("07",))
            self.assertIn("Refused 07, 08", said)
            for name in names:
                self.assertIn(name, said)
            self.assertEqual((ended, self.git("rev-parse", "HEAD"), self.git("diff", "--cached", "--name-only")),
                             ([], first, ""), said)
        # A file one of them needs, then one of their own that session 16 writes too.
        self.circle()
        self.wrote("08", "code/b.ts", 'import { c } from "./c.ts";\nimport { d } from "./d.ts";\n')
        self.wrote("16", "code/d.ts", "export const d = 1;\n")
        refused("code/d.ts, which session 16 still writes", ship_works("16"))
        self.wrote("08", "code/b.ts", 'import { c } from "./c.ts";\n')
        self.wrote("16", "code/c.ts", "export const c = 2;\n")
        refused("code/c.ts, which session 16 still writes", ship_works("16"))
        # One of the named sessions works.
        refused("code/b.ts, which session 08 still writes", busy=("08",))
        # One red, in one session's file.
        self.held["16"] = self.seat("16")
        skill = ".claude/skills/x/SKILL.md"
        self.wrote("08", skill, "word " * 2001)
        refused(f"{skill} holds 2001 words, past its ceiling of 2000")
        self.wrote("08", skill, "word\n")
        token = "ghp_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))
        self.wrote("08", "code/key.ts", f'export const key = "{token}";\n')
        refused("code/key.ts, line 1")
        self.wrote("08", "code/key.ts", "export const key = 1;\n")
        # Session 08 takes a new turn and writes while the stop waits behind another save.
        with open(os.path.join(self.root, ".claude", "state", "8-ship", "save.lock"), "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)

            def wakes() -> None:
                time.sleep(4)
                self.wrote("08", "code/late.ts", "export const late = 1;\n")
                with open(os.path.join(self.root, "..", "home", ".claude", "sessions", "08.json"), "w") as r:
                    json.dump({"sessionId": "sid-08", "pid": os.getpid(), "status": "busy"}, r)
                fcntl.flock(f, fcntl.LOCK_UN)
            late = threading.Thread(target=wakes)
            late.start()
            refused("code/late.ts, which session 08 still writes")
            late.join()
        # Mended, the same stop goes.
        self.wrote("08", "code/key.ts", "export const key = 1;\n")
        self.assertEqual(self.together("07", "08", busy=("16",))[1], ["07", "08"])

    # Guards: a whole team paused for a save, then refused: the finished sessions' code needed the resting ones'.
    def test_one_save_takes_a_stages_files_and_ends_the_finished_sessions_alone(self):
        remote = os.path.join(self.root, "..", "remote.git")
        self.git("init", "-q", "--bare", remote)
        self.git("remote", "add", "origin", remote)
        self.git("push", "-q", "-u", "origin", "work")
        self.stage()
        self.assertIn("code/b.ts needs code/c.ts, which session 16 still writes", self.alike("07", "08")[1])
        dry, said, ended = self.alike("07", "08", "with", "16")
        self.assertIn("4 paths would be committed", dry)
        self.assertIn("4 paths successfully committed to work.", said)
        self.assertIn("Session 16 goes on", said)
        self.assertEqual(ended, ["07", "08"])
        self.assertTrue(os.path.isfile(os.path.join(self.root, ".claude/state/sessions/16/record.json")))
        self.assertEqual(self.saved(), ["code/a.ts", "code/b.ts", "code/c.ts", "code/own.ts"])
        self.assertEqual(self.git("rev-list", "--count", "origin/work..HEAD").strip(), "1")
        self.assertEqual(self.git("ls-remote", "origin", "refs/heads/work").split()[0],
                         self.git("rev-parse", "HEAD~1").strip())

    # Guards: a resting session ended by a slip, a half-done file saved, a red saved with a stage.
    def test_a_file_at_work_or_one_red_refuses_a_stages_save_whole(self):
        self.stage()
        self.held["17"] = self.seat("17")
        first = self.stands()

        def refused(name: str, *words: str, busy: tuple = ("17",)) -> str:
            dry, said, ended = self.alike(*(words or ("07", "08", "with", "16")), busy=busy)
            self.assertIn(name, said)
            self.assertEqual((ended, self.stands()[:2]), ([], first[:2]), said)
            return dry
        # The resting session works again: the reading says it is all that holds the save.
        dry = refused("code/c.ts, which session 16 still writes", busy=("16", "17"))
        self.assertIn("Session 16 still writes 2 of these files", dry)
        self.assertIn("Nothing else holds it", dry)
        # A session at work, named nowhere, writes one of these files too.
        self.wrote("17", "code/own.ts", "export const own = 2;\n")
        theirs = "code/own.ts, which session 17 still writes"
        self.assertIn(theirs, refused(theirs))
        dry = self.together("dry", "07", "08", "with", "16", busy=("16", "17"))[0]
        self.assertIn("Session 16 still writes 2 of these files", dry)
        self.assertIn(f"Once they rest, this still holds it:\nThey wrote {theirs}", dry)
        self.held["17"] = self.seat("17")
        # A needed file: at work's, then nowhere at all, read dry while every session works.
        for text, why in (("export const d = 1;\n", "session 17 still writes"), ("", "no file here holds")):
            self.wrote("16", "code/c.ts", 'import { d } from "./d.ts";\n')
            if text:
                self.wrote("17", "code/d.ts", text)
            else:
                os.remove(os.path.join(self.root, "code/d.ts"))
            hold = f"code/c.ts needs code/d.ts, which {why}"
            self.assertIn(hold, refused(hold))
            self.assertIn(hold, self.together("dry", "07", "08", "with", "16", busy=("07", "08", "16", "17"))[0])
        self.wrote("16", "code/c.ts", "export const c = 1;\n")
        # One red, in the resting session's own file, by each check that reads it.
        skill = ".claude/skills/x/SKILL.md"
        self.wrote("16", skill, "word " * 2001)
        red = f"{skill} holds 2001 words, past its ceiling of 2000"
        self.assertIn(red, refused(red))
        self.wrote("16", skill, "word\n")
        token = "ghp_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))
        self.wrote("16", "code/key.ts", f'export const key = "{token}";\n')
        self.assertIn("code/key.ts, line 1", refused("code/key.ts, line 1"))
        self.wrote("16", "code/key.ts", "export const key = 1;\n")
        # A finished session's turn runs again, with nothing unsaved: it is not ended mid-turn.
        self.held["17"] = self.seat("17")
        self.assertIn("Session 17 still works", refused("session 17 still works", "17", "with", "07", "08", "16"))
        # A save that crashes ends nobody.
        with patch.object(STOP.successor, "SHIP", os.path.join(self.root, "gone.py")):
            self.assertIn("Its checks crashed", self.together("dry", "07", "08", "with", "16")[0])
            said, ended = self.together("07", "08", "with", "16")
            self.assertTrue(said.startswith("Refused 07, 08, 16"), said)
            self.assertEqual(ended, [])
        # Words that name no clear side touch nothing.
        for words in (("07", "with"), ("with", "16"), ("07", "08", "with", "08"), ("07", "with", "16", "with", "08"),
                      ("07", "with", "41"), ("07", "with", "09"), ("07", "with", "16", "keep", "all"), ("dry",)):
            said, ended = self.together(*words)
            self.assertIn("othing stopped", said, words)
            self.assertEqual((ended, self.stands()[:2]), ([], first[:2]), words)
        self.assertEqual(self.alike("07", "08", "with", "16", busy=("17",))[2], ["07", "08"])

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
