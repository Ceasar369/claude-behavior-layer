#!/usr/bin/env python3
"""Check hooks/8-ship.py leaves out what should not ship, and refuses a save or a push on a secret, with no scanner or on a red Lint line, and holds a push that would waste GitHub's minutes; and that each push says the tests it adds, and each deploy its minutes."""

import fcntl
import importlib.util
import json
import os
import secrets
import shutil
import string
import subprocess
import sys
import tempfile
import time
import unittest

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(CLAUDE, "hooks", "8-ship.py")


def load(name: str, path: str):
    """One file of the layer, loaded as a module."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ship = load("ship", HOOK)
RUN = load("push_run", os.path.join(CLAUDE, "tools", "push-run.py"))
sys.path.insert(0, os.path.join(CLAUDE, "lib"))
import panes  # noqa: E402
import transcripts  # noqa: E402
from unittest.mock import patch  # noqa: E402

# A stand-in for push-lint.ts, handed the ship's base as $1, then `staged`.
RED_LINT = ["sh", "-c", 'echo "$1 $2" > asked; '
                        'echo "green · docs · Lint · 7s"; '
                        'echo "red   · host · Lint · 7s"; '
                        'echo "  Found 1 error."; echo "Lint is red."; exit 1', "sh"]


class Done(Exception):
    pass


class Words(list):
    event = {"session_id": "a-session"}

    def first(self) -> str:
        return self[0] if self else ""


def run(where: str, *args: str) -> str:
    return subprocess.run(["git", "-C", where, *args], capture_output=True, text=True, check=True).stdout


class Ship(unittest.TestCase):
    """A project of its own, its branch tracking a bare remote, its git push stood in for and counted."""

    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top)
        remote, self.root = os.path.join(self.top, "remote.git"), os.path.join(self.top, "project")
        run(self.top, "init", "--bare", "-q", remote)
        run(self.top, "init", "-q", "-b", ship.BRANCH, self.root)
        run(self.root, "config", "user.name", "Committer 1")
        run(self.root, "config", "user.email", "ship-test@example.invalid")
        # The project's own rules, where this layer sits in one: a fix's copy holds none.
        rules = os.path.join(os.path.dirname(CLAUDE), ".gitleaks.toml")
        if os.path.isfile(rules):
            shutil.copy(rules, self.root)
        self.write("pnpm-workspace.yaml", "packages: []\n")
        self.write(".gitignore", ".claude/state/\n")
        self.write("src/kept.py", "x = 0\n")
        self.write(".claude/kept.md", "x\n")
        run(self.root, "add", "-A")
        run(self.root, "commit", "-q", "-m", "First")
        run(self.root, "remote", "add", "origin", remote)
        run(self.root, "push", "-q", "-u", "origin", ship.BRANCH)

        self.pushed, self.watched = 0, []
        git = ship.git

        def stand_in(*args):
            if args[:1] == ("push",):
                self.pushed += 1
                return subprocess.CompletedProcess(args, 0, "", "")
            return git(*args)

        def done(line, end=False):
            raise Done(line)

        def watch(sha, session_id, code):
            self.watched.append((sha, session_id, code))
            return ship.WATCHING

        def prove(sha, log):
            self.proved.append(sha)
            return self.proof_exit

        def push_run(sha, session_id, code, began):
            """The push run, in place and at once, never left running alone."""
            self.runs.append(RUN.run(sha, session_id, code, began, ship, prove))

        self.proved, self.runs, self.proof_exit = [], [], 0
        for name, value in (("git", stand_in), ("publish_alone", lambda: None),("LINT", RED_LINT),
                            ("watch", watch), ("push_run", push_run), ("others", lambda files, session_id: {}),
                            ("idle", lambda nn: False), ("STYLE", ["true"]),
                            ("AUDIT", ["true"]), ("TAKE_AWAY", ["true"]), ("JOBS", ["true"]),
                            # lib/roads.py reads and writes the real project's state, never this one's.
                            ("needs_me", lambda: ""), ("count_roads", lambda: None),
                            ("building", lambda session_id: ""),
                            ("TEST_LOG", os.path.join(self.top, "no-test-log"))):
            self.addCleanup(setattr, ship, name, getattr(ship, name, None))
            setattr(ship, name, value)
        for name, value in (("ROOT", self.root), ("done", done)):
            self.addCleanup(setattr, ship.hook, name, getattr(ship.hook, name))
            setattr(ship.hook, name, value)

    def write(self, name: str, text: str) -> None:
        path = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def ship(self, word: str) -> str:
        self.addCleanup(setattr, ship.hook, "words", ship.hook.words)
        ship.hook.words = lambda trigger: Words(word.split())
        with self.assertRaises(Done) as said:
            ship.main()
        return str(said.exception)

    def stub(self, name: str, value) -> None:
        self.addCleanup(setattr, ship, name, getattr(ship, name, None))
        setattr(ship, name, value)

    def kept(self) -> int:
        return len(run(self.root, "log", "--oneline", "@{u}..HEAD").splitlines())

    def saved(self) -> list:
        """The paths the last commit holds."""
        return run(self.root, "show", "--name-only", "--format=", "HEAD").split()

    def status(self) -> list:
        return run(self.root, "status", "--porcelain", "--untracked-files=all").splitlines()

    def shipped(self) -> str:
        """SHIPS' last line, as the Tests tab reads it."""
        with open(os.path.join(self.root, ship.SHIPS)) as f:
            return f.read().splitlines()[-1]

    def token(self) -> str:
        """A secret made here, never written in this file, so no scan of it flags it."""
        return "ghp_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))

    def with_lint(self) -> None:
        """The project holds push-lint.ts and its proof file, committed and pushed."""
        # Committed and pushed, so only the change under test is shipped.
        self.write(ship.LINT_FILE, "")
        self.write(ship.PROOF_FILE, 'const NOT_CODE = [\n  ".claude/",\n];\n')
        self.write(".gitignore", ".claude/state/\nasked\n")
        run(self.root, "add", "-A")
        run(self.root, "commit", "-q", "-m", "Lint")
        run(self.root, "push", "-q")

    def asked(self) -> str:
        """The base lint was asked about, and how, or "" when it was not."""
        path = os.path.join(self.root, "asked")
        if not os.path.isfile(path):
            return ""
        with open(path) as f:
            return f.read().strip()

    def fresh(self) -> None:
        """A new project, as setUp builds it."""
        self.doCleanups()
        self.setUp()

    # Guards: an idle session's files left with a saving answer naming no way, so another session asked
    # to resume it; a working session's half-done files taken.
    def test_an_idle_sessions_files_name_their_way_and_ride_its_number(self):
        theirs = [f"src/s03-{n}.py" for n in range(35)]
        for path in ["src/mine.py", *theirs]:
            self.write(path, "x = 1\n")
        self.stub("others", lambda files, session_id: {p: "03" for p in theirs if p in files})
        self.stub("idle", lambda nn: nn == "03")
        said = self.ship("")
        self.assertTrue(said.endswith(f"- src/s03-9.py, session 03's\n{ship.IDLE.format(nn='03')}"), said)
        self.assertEqual(self.saved(), ["src/mine.py"])
        self.assertIn("A push needs them now → /8-ship 03.", said)
        said = self.ship("03")
        self.assertEqual(said, f"35 paths successfully committed to {ship.BRANCH}.")
        self.assertEqual(sorted(self.saved()), sorted(theirs))
        # A working session's files wait for its own ship.
        self.write("src/s03-0.py", "x = 2\n")
        self.stub("idle", lambda nn: False)
        self.assertEqual(self.ship("03"), f"Nothing was saved. {ship.WORKING.format(nn='03')}")
        self.assertEqual(self.status(), [" M src/s03-0.py"])

    # Guards: a push carrying a running session's prototype; a neighbour's staged move riding a ship that
    # left its files out; a stray file riding a push from the root.
    def test_a_save_carries_only_this_sessions_own_files(self):
        self.write("src/mine.py", "x = 1\n")
        self.write("src/theirs.py", "x = 2\n")
        self.write("src/kept.py", "x = 3\n")
        asked = []
        self.stub("others", lambda files, session_id: asked.append(files) or {
            "src/theirs.py": "07", "src/kept.py": "07"})
        said = self.ship("")
        self.assertEqual(said, "\n".join([
            f"1 path successfully committed to {ship.BRANCH}.", ship.OTHERS,
            "- src/kept.py, session 07's", "- src/theirs.py, session 07's", ship.WORKING.format(nn="07")]))
        self.assertEqual(asked, [{"src/mine.py", "src/theirs.py", "src/kept.py"}])
        self.assertEqual(self.saved(), ["src/mine.py"])
        # Both wait whole in the working tree, for their own seat's ship.
        self.assertEqual(self.status(), [" M src/kept.py", "?? src/theirs.py"])
        # A left-out file staged already is unstaged.
        self.fresh()
        self.write("src/theirs.py", "x = 2\n")
        run(self.root, "add", "src/theirs.py")
        self.stub("others", lambda files, session_id: {"src/theirs.py": "07"})
        self.assertEqual(self.ship(""), f"Nothing to ship.\n{ship.OTHERS}\n- src/theirs.py, session 07's\n"
                                        + ship.WORKING.format(nn="07"))
        self.assertEqual(self.status(), ["?? src/theirs.py"])
        # A new file at the root stays out until added by name.
        self.fresh()
        self.write("stray.json", "{}\n")
        self.write("scratch/note.md", "x\n")
        self.write("src/mine.py", "x = 1\n")
        said = self.ship("")
        self.assertEqual(said, "\n".join([
            f"1 path successfully committed to {ship.BRANCH}.", ship.STRAYS, "- scratch/note.md", "- stray.json"]))
        self.assertEqual(self.saved(), ["src/mine.py"])
        run(self.root, "add", "stray.json")
        self.assertEqual(self.ship(""), "\n".join([
            f"1 path successfully committed to {ship.BRANCH}.", ship.STRAYS, "- scratch/note.md"]))
        self.assertEqual(self.saved(), ["stray.json"])

    # Guards: a secret committed by a save, kept in git's history on a shared branch; a push going out with
    # nothing left, its bar on the Tests tab never ending; a secret pushed to GitHub, from a commit no save
    # scanned; a save or a push going out unscanned for secrets on a Mac with no scanner.
    def test_a_secret_never_leaves_in_a_save_or_a_push(self):
        token = self.token()
        self.write("src/leak.py", f'token = "{token}"\n')
        self.write("src/clean.py", "x = 1\n")
        said = self.ship("")
        self.assertEqual(said, "\n".join([
            f"1 path successfully committed to {ship.BRANCH}.", ship.FLAGGED, "- src/leak.py, line 1: github-pat"]))
        self.assertNotIn(token, said)
        self.assertEqual(self.saved(), ["src/clean.py"])
        self.assertEqual(self.status(), ["?? src/leak.py"])
        # A push of a flagged file alone pushes nothing.
        self.fresh()
        self.write("src/leak.py", f'token = "{self.token()}"\n')
        said = self.ship("push")
        self.assertEqual(said, f"Nothing to push.\n{ship.FLAGGED}\n- src/leak.py, line 1: github-pat")
        self.assertEqual((self.pushed, self.kept()), (0, 0))
        self.assertTrue(self.shipped().endswith(" · nothing left to push"), self.shipped())
        # A push refused on a secret in a commit made by hand.
        self.fresh()
        token = self.token()
        self.write("src/leak.py", f'token = "{token}"\n')
        run(self.root, "add", "-A")
        run(self.root, "commit", "-q", "-m", "A commit made by hand")
        said = self.ship("push")
        self.assertIn("Nothing was pushed: 1 commit kept on", said)
        self.assertIn("The secret scan flagged:\n- src/leak.py, line 1: github-pat", said)
        self.assertNotIn(token, said)
        self.assertEqual((self.pushed, self.kept()), (0, 1))
        # Its refusal keeps its reason, for the Tests tab.
        self.assertTrue(self.shipped().endswith(" · the secret scan flagged leak.py"), self.shipped())
        # No gitleaks: nothing is saved or pushed.
        self.fresh()
        self.addCleanup(setattr, ship.shutil, "which", ship.shutil.which)
        ship.shutil.which = lambda name: None
        self.write("src/clean.py", "x = 1\n")
        said = self.ship("push")
        self.assertEqual(said, f"Nothing was saved or pushed.\n{ship.NO_SCANNER}")
        self.assertEqual((self.pushed, self.kept(), self.status()), (0, 0, ["?? src/clean.py"]))

    # Guards: a red saved commit, waiting for a neighbour's push to carry it; code pushed past a red Lint line, the
    # lint's refusal gone; a session's own red file pushed as if another session's.
    def test_a_red_lint_line_saves_or_pushes_nothing_of_the_pushing_sessions(self):
        self.with_lint()
        # A save never asks the whole check: a session's files pass it only beside its team's.
        self.write("src/a.ts", "export const a = 1;\n")
        self.assertEqual(self.ship(""), f"1 path successfully committed to {ship.BRANCH}.")
        self.assertEqual(self.asked(), "")
        # A code push on a red Lint line is refused.
        self.fresh()
        self.with_lint()
        self.write("src/a.ts", "export const a = 1;\n")
        said = self.ship("push")
        self.assertEqual(said, "\n".join([
            "Nothing was saved or pushed.", "red   · host · Lint · 7s", "  Found 1 error.", "Lint is red."]))
        self.assertEqual(self.asked(), "@{u} staged")
        self.assertEqual((self.pushed, self.kept()), (0, 0))
        self.assertTrue(self.shipped().endswith(" · lint red: host · Lint"), self.shipped())
        # A red Lint line naming the pushing session's file is refused.
        self.fresh()
        self.with_lint()
        self.write("src/a.ts", "export const a = 1;\n")
        named = ["sh", "-c", 'echo "red   · host · Lint · 7s"; echo "  file · src/a.ts"; '
                             'echo "  file · src/b.ts"; echo "Lint is red."; exit 1', "sh"]
        self.stub("LINT", named)
        self.stub("writers", lambda files, session_id: {"src/a.ts": "", "src/b.ts": "21"})
        self.assertIn("Nothing was saved or pushed.", self.ship("push"))
        self.assertEqual((self.pushed, self.kept()), (0, 0))
        self.assertTrue(self.shipped().endswith(" · lint red on a.ts"), self.shipped())
        # The same red, on files the pushing session never wrote: it saves, naming each, and the push holds.
        ship.writers = lambda files, session_id: {"src/a.ts": "21"}
        said = self.ship("push")
        self.assertIn(f"Saved, not pushed: 1 commit kept on {ship.BRANCH}.\n{ship.HELD_RED}\n"
                      "- src/a.ts, session 21's\n- src/b.ts, no running session's", said)
        self.assertEqual(self.pushed, 0)

    # Guards: a save reading every unpushed file, over a minute long; a red file saved by the session that wrote it.
    def test_a_save_reads_its_own_files_style_and_names_alone(self):
        self.write(ship.NAMES_FILE, "")
        self.write(".gitignore", ".claude/state/\nasked\n")
        run(self.root, "add", "-A")
        run(self.root, "commit", "-q", "-m", "Names")
        self.stub("STYLE", ["sh", "-c", 'for f in "$@"; do case $f in *styled*) echo "$f";; esac; done', "sh"])
        self.stub("NAMED", ["sh", "-c", 'cat > asked; sed -n "s/named.ts$/named.ts:3/p" asked; ! grep -q named asked'])
        self.stub("writers", lambda files, session_id: {rel: "" for rel in files})
        before = self.kept()
        for name in ("clean", "styled", "named"):
            self.write(f"src/{name}.ts", "export const a = 1;\n")
        self.assertEqual(self.ship(""), "\n".join([
            "Nothing was saved.", ship.OWN_RED, f"- src/named.ts, line 3: {ship.NAME_IT}",
            "- src/styled.ts: `node_modules/.bin/biome check src/styled.ts` shows why."]))
        self.assertEqual(self.asked().split(), ["src/clean.ts", "src/named.ts", "src/styled.ts"])
        # What the ship staged is unstaged again.
        self.assertEqual((self.kept(), len(self.status())), (before, 3))
        # The same reds, in files the shipping session never wrote: the save goes, naming each.
        ship.writers = lambda files, session_id: {"src/named.ts": "21"}
        self.assertEqual(self.ship(""), "\n".join([
            f"3 paths successfully committed to {ship.BRANCH}.", ship.PASSED,
            "- src/named.ts, session 21's", "- src/styled.ts, no running session's"]))

    # Guards: a skill written by shell past its ceiling, saved unchecked; a neighbour's breach holding a ship that
    # never wrote it; a deleted file read as if shipped.
    def test_a_ship_past_lean_words_saves_nothing_of_the_shipping_sessions(self):
        skill = ".claude/skills/x/SKILL.md"
        self.write(skill, "word " * 2001)
        self.stub("writers", lambda files, session_id: {rel: "" for rel in files})
        self.assertEqual(self.ship("push"), "\n".join([
            "Nothing was saved or pushed.", ship.LEAN_RED, f"- {skill} holds 2001 words, past its ceiling of 2000: cut 1 first"]))
        self.assertEqual((self.pushed, self.kept(), sorted(self.status())), (0, 0, [f"?? {skill}"]))
        # The same breach, in a file the shipping session never wrote: the save goes, naming it.
        ship.writers = lambda files, session_id: {skill: "21"}
        self.assertEqual(self.ship(""), "\n".join([
            f"1 path successfully committed to {ship.BRANCH}.", ship.LEAN_PASSED, f"- {skill}, session 21's"]))
        # Its deletion is never read.
        os.remove(os.path.join(self.root, skill))
        ship.writers = lambda files, session_id: {rel: "" for rel in files}
        self.assertEqual(self.ship(""), f"1 path successfully committed to {ship.BRANCH}.")

    # Guards: a session that committed, read a flow red, and offered to find the break in a
    # neighbour's files.
    def test_a_red_test_at_a_commit_is_typed_to_its_owner_alone(self):
        red = ("The almanac is published, but its tests read red: 1 of 2 tests failed.\n"
               "red · flow 125 fits the format.\nfile · src/sent.tsx\nThe behaviour layer is published.")
        typed = []
        for said, whose in ((red, {"src/sent.tsx": "08"}), (red, {}), ("The almanac is published.", {"src/sent.tsx": "08"})):
            with patch.object(transcripts, "writers", lambda files, first: whose), \
                    patch.object(panes, "pane_of", lambda nn: f"pane {nn}"), \
                    patch.object(panes, "say", lambda pane, line: typed.append((pane, line))):
                ship.tell(said, "0da4745fb1")
        self.assertEqual(typed, [("pane 08", ship.THEIRS.format(
            sha="0da4745f", files="src/sent.tsx", red="Red: flow 125 fits the format."))])

    # Guards: this Mac's proof holding GitHub back many minutes; a push GitHub fails seen by
    # nobody once the ship returns; one word retried forever on a red; two pushes at once.
    def test_a_push_reaches_github_at_once_and_one_word_covers_three_reds(self):
        self.with_lint()
        self.stub("LINT", ["true"])
        self.write("src/clean.py", "x = 1\n")
        said = self.ship("push")
        head = run(self.root, "rev-parse", "HEAD").strip()
        self.assertEqual(said, "1 commit saved. " + ship.PROVES.format(sha=head[:8]))
        self.assertEqual(self.proved, [head])
        self.assertEqual(self.runs[-1], " ".join([
            f"{head[:8]}, your push reached GitHub. This Mac's own checks run beside GitHub's.",
            "Tests: 0 added, 0 removed; test files: 0 added, 0 removed. Test minutes on this Mac since "
            "the last push: unknown. Test files past 30 seconds on GitHub: unknown.", ship.WATCHING]))
        self.assertEqual((self.pushed, self.watched), (1, [(head, "a-session", True)]))
        # Red here: the push still reached GitHub, and the same word covers its fix, three reds at most.
        self.proof_exit = 1
        for n, left in ((1, "try 2 of 3"), (2, "try 3 of 3"), (3, "this was its last try")):
            self.write("src/clean.py", f"x = {n + 1}\n")
            self.ship("push")
            self.assertIn("your push: this Mac's own checks read red; nothing deploys", self.runs[-1])
            self.assertIn("never loosen a test", self.runs[-1])
            self.assertTrue(self.runs[-1].endswith(f"the same word covers it, {left}."), self.runs[-1])
        self.assertEqual((self.pushed, ship.tries()), (4, {"--": 3}))
        self.write("src/clean.py", "x = 9\n")
        self.assertIn(ship.SPENT, self.ship("push"))
        # My "push now" sends it. Only GitHub's green clears the count, in tools/push-watch.py.
        self.proof_exit = 0
        self.ship("push now")
        self.assertEqual((self.pushed, ship.tries()), (5, {"--": 3}))
        # While a run proves, the next push word waits.
        lock = os.path.join(self.root, ship.RUN_LOCK)
        with open(lock, "w") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            self.write("src/clean.py", "x = 10\n")
            self.assertIn(ship.PROVING_LAST, self.ship("push"))
        # A push changing no code proves nothing, and goes at once.
        self.fresh()
        self.with_lint()
        self.write(".claude/note.md", "x\n")
        said = self.ship("push now")
        self.assertIn(ship.SENDS.format(sha=run(self.root, "rev-parse", "HEAD").strip()[:8]), said)
        self.assertEqual((self.pushed, self.proved), (1, []))

    # Guards: a red's fix pushed unproven on GitHub's shape, red again: one more loop.
    def test_after_githubs_red_the_next_push_waits_for_its_red_files_green_in_a_box(self):
        self.with_lint()
        self.stub("LINT", ["true"])
        red = "code/app/backend/src/a.test.ts"
        ship.red_files("--", [red, "code/app/backend/src/a.ts"])
        # A project without the box's tool: its push never waits for a box.
        self.write("src/clean.py", "x = 3\n")
        self.assertNotIn(ship.UNBOXED.split("{")[0], self.ship("push"))
        self.assertEqual(self.pushed, 1)
        self.write(".claude/tools/red-box.py", "")
        self.write("src/clean.py", "x = 1\n")
        waits = ship.UNBOXED.format(files=red, nn="--")
        self.assertIn(waits, self.ship("push"))
        head = run(self.root, "rev-parse", "HEAD").strip()
        # Green on another commit, or red on this one, still waits.
        for sha, green in (("0" * 40, True), (head, False)):
            ship.boxed("--", sha, green)
            self.assertIn(waits, self.ship("push"))
        self.assertEqual(self.pushed, 1)
        ship.boxed("--", head, True)
        self.assertEqual(self.ship("push"), "2 commits saved. " + ship.PROVES.format(sha=head[:8]))
        # GitHub's green clears it: the next push goes as before.
        ship.counted("--", False)
        self.assertEqual(ship.reds(), {})
        self.write("src/clean.py", "x = 2\n")
        self.assertNotIn(ship.UNBOXED.split("{")[0], self.ship("push"))
        self.assertEqual(self.pushed, 3)

    # Guards: 271 test files added in 13 days, and 194 test minutes before one push, seen by nobody; a fix taking
    # 124 minutes from its tests to my server, its slowest stage named by nobody.
    def test_a_push_and_a_deploy_say_their_tests_and_minutes(self):
        now = time.time()

        def at(minutes_ago: float) -> str:
            return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now - minutes_ago * 60))
        self.write("src/old.test.ts", 'test("a", () => {});\n  it("b", () => {});\n')
        self.write("src/far.test.ts", 'test("c", () => {});\n')
        run(self.root, "add", "-A")
        run(self.root, "commit", "-q", "-m", "Tests")
        run(self.root, "push", "-q")
        os.makedirs(os.path.dirname(os.path.join(self.root, ship.SHIPS)))
        with open(os.path.join(self.root, ship.SHIPS), "w") as f:
            f.write(f"{at(120)} · pushed 0123abcd · 9s · session 12 · pid 1\n")
        self.write(ship.SLICE_FILE, 'export const HOST_TIMES: Record<string, number> = {\n'
                                    '  "src/far.test.ts": 31,\n  "src/other.test.ts": 40,\n  "src/quick.test.ts": 5,\n};\n')
        log = os.path.join(self.top, "test-log")
        with open(log, "w") as f:
            f.write("\n".join([
                f"{at(180)} · kept · session 07, in src · exit 0 · 300s · claude 1 · pid 2 · {self.root}/ · node a",
                f"{at(101)} · kept · session 07, in src · exit 0 · 60s · claude 1 · pid 3 · {self.root}/ · node b",
                f"{at(90)} · kept · session 12, in src · exit 0 · 60s · claude 1 · pid 4 · {self.root}/ · node c",
                f"{at(50)} · starts · session 07, in src · memory free 70% (needs 40 or more)",
                f"{at(40)} · ends · session 07, in src · exit 0 · claude 1 · {self.root}/ · node d",
                f"{at(20)} · kept · session 07, in src · exit 1 · 120s · claude 1 · pid 5 · {self.root}/ · node e",
                f"{at(19)} · check · session 07, in src · lint · exit 0 · 3s · claude 1 · pid 6 · {self.root}/ · lint",
                ""]))
        self.stub("TEST_LOG", log)
        self.stub("seat", lambda session_id: "07")
        os.remove(os.path.join(self.root, "src/old.test.ts"))
        self.write("src/new.test.ts", 'test("d", () => {});\ntest("e", () => {});\n  it("f", () => {});\n')
        self.write("src/far.test.ts", 'test("c", () => {});\n  it("g", () => {});\n')
        self.ship("push")
        self.assertIn(
            " Tests: 4 added, 2 removed; test files: 1 added, 1 removed. Test minutes on this Mac since the "
            "last push: 14, in 4 runs. 2 test files pass 30 seconds on GitHub; this push changes 1 of them: "
            "src/far.test.ts, 31 s. ", self.runs[-1])
        with open(os.path.join(self.root, ship.TRIPS)) as f:
            trip = json.loads(f.read().splitlines()[-1])
        # Its clock starts at my push word: the seat's tests before it never count.
        self.assertEqual({k: trip[k] for k in ("commit", "session", "tests", "files", "mac")}, {
            "commit": run(self.root, "rev-parse", "HEAD").strip(), "session": "07",
            "tests": [4, 2], "files": [1, 1], "mac": [4, 14]})
        self.assertLess(abs(time.mktime(time.strptime(trip["began"], "%Y-%m-%d %H:%M:%S")) - time.time()), 60)
        # Without the test limit's log, its minutes are unknown, never zero.
        self.stub("TEST_LOG", os.path.join(self.top, "gone"))
        self.write("src/clean.py", "x = 1\n")
        self.ship("push")
        self.assertIn("Test minutes on this Mac since the last push: unknown.", self.runs[-1])
        # A deploy says its minutes from its first push.
        self.fresh()
        now = time.time()

        def at(minutes_ago: float) -> str:
            return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now - minutes_ago * 60))

        def commit(name: str, text: str) -> str:
            self.write(name, text)
            run(self.root, "add", "-A")
            run(self.root, "commit", "-q", "-m", name)
            return run(self.root, "rev-parse", "HEAD").strip()
        served = run(self.root, "rev-parse", "HEAD").strip()
        first = commit("src/a.test.ts", 'test("a", () => {});\ntest("b", () => {});\n')
        fix = commit("src/a.test.ts", 'test("a", () => {});\n')
        # Pushed in two pushes: the deploy counts from the first's push word, and its
        # tests by what reaches my server: one added, the other added and removed.
        os.makedirs(os.path.join(self.root, ".claude", "state", "8-ship"))
        with open(os.path.join(self.root, ship.TRIPS), "w") as f:
            f.write(json.dumps({"pushed": at(100), "commit": first, "session": "03", "began": at(110)}) + "\n")
            f.write(json.dumps({"pushed": at(60), "commit": fix, "session": "03", "began": at(65)}) + "\n")
        self.write(ship.WATCHED, f"{at(90)} · {first[:8]} · session 03 · typed · GitHub's checks successfully passed.\n")
        deploy = os.path.join(self.top, "deploy")
        os.makedirs(deploy)
        for name, text, minutes_ago in (
                ("before.json", json.dumps({"commit": served}), 20),
                ("door-1.log", "The deploy is refused: the proof is red.\n", 40),
                ("door-2.log", f"The proof is green.\nThe deploy may go: GitHub's checks are green for {fix[:8]}.\n", 20),
                ("after.json", json.dumps({"commit": fix, "gates": {"secrets": 2.4, "install": 4}}), 15)):
            with open(os.path.join(deploy, name), "w") as f:
                f.write(text)
            os.utime(os.path.join(deploy, name), (now - minutes_ago * 60,) * 2)
        span = f"from your push word, at {at(110)[11:16]}, to your server, at {at(15)[11:16]}"
        self.assertEqual(ship.deployed(fix, deploy), (
            f"Red: the deploy of {fix[:8]} took 95 minutes, past 15, {span}. Tests: 1 added, 0 removed. "
            "Slowest: the deploy's door, 70 minutes. Proposed fix: " + ship.FIXES["the deploy's door"] + "."))
        self.stub("RED_PAST", 120)
        self.assertEqual(ship.deployed(fix, deploy),
                         f"The deploy of {fix[:8]} took 95 minutes, {span}. Tests: 1 added, 0 removed.")

    def held(self, word: str, why: str) -> None:
        """A push refused for `why`, its commit kept, its reason on the Tests tab."""
        said = self.ship(word)
        self.assertTrue(said.startswith(f"Saved, not pushed: 1 commit kept on {ship.BRANCH}.\n{why}"), said)
        self.assertEqual((self.pushed, self.kept(), self.status()), (0, 1, []))
        self.assertTrue(self.shipped().endswith(f" · {why.splitlines()[0][:120]}"), self.shipped())

    def counted(self, **got) -> None:
        """The minutes tool, stood in for: what GitHub says, or its failure."""
        class Tool:
            Unread = type("Unread", (Exception,), {})
            said = staticmethod(lambda got: f"{got['left']} left")

            @staticmethod
            def read(base):
                if "fails" in got:
                    raise Tool.Unread(got["fails"])
                return {"going": [], "left": 3000, **got}
        self.stub("minutes", lambda: Tool)

    # Guards: GitHub's minutes running out with nobody told; a push with no code, spending GitHub's minutes for
    # nothing it checks; a push beside a building team, its checks paid twice; a session passing every hold by
    # itself, on a word I never said.
    def test_a_push_waits_on_minutes_no_code_or_a_building_team_until_my_push_now(self):
        floor = ship.project.MINUTES
        self.addCleanup(setattr, ship.project, "MINUTES", floor)
        ship.project.MINUTES = {**floor, "floor": 600}
        self.write("src/clean.py", "x = 1\n")
        self.counted(going=["0123456789"])
        self.held("push", ship.GOING.format(sha="01234567") + "\n3000 left")
        self.counted(left=599)
        self.held("push", f"Under 600 GitHub minutes are left.\n{ship.MY_WORD}\n599 left")
        self.counted(fails="no network")
        self.held("push", f"GitHub's minutes were not read: no network\n{ship.MY_WORD}")
        self.counted(left=599)
        self.assertIn("\n599 left", self.ship("push now"))
        self.assertIn("your push reached GitHub.", self.runs[-1])
        # A push with no code waits for the next.
        self.fresh()
        self.with_lint()
        self.write(".claude/note.md", "x\n")
        self.held("push", ship.NO_CODE)
        # A push waits while another team builds.
        self.fresh()
        self.write("src/clean.py", "x = 1\n")
        self.stub("building", lambda session_id: "50")
        self.held("push", ship.BUILDING.format(lead="50"))
        self.ship("push now")
        self.assertIn("your push reached GitHub.", self.runs[-1])
        # Push now is my word alone.
        path = os.path.join(self.top, "transcript.jsonl")
        for mine, goes in (("Push it now.", True), ("ok, push now please", True), ("Don't push now.", False),
                           ("Push once team 50 ends.", False)):
            with self.subTest(mine=mine):
                with open(path, "w") as f:
                    f.write(json.dumps({"type": "user", "message": {"content": mine}}) + "\n")
                    f.write(json.dumps({"type": "assistant", "message": {"content": [
                        {"type": "text", "text": "I push now."}]}}) + "\n")
                self.assertEqual(ship.asked_now(path), goes)
                os.remove(path)
                path += "x"
        self.assertFalse(ship.asked_now(""))

    # Guards: a session publishing before my one push; a plain /8-ship push from any session passing.
    def test_a_sessions_own_push_waits_for_my_word_its_missions_grant_or_its_own_red(self):
        import missions
        self.with_lint()
        self.stub("LINT", ["true"])
        self.stub("seat", lambda session_id: "42")
        mission = os.path.join(self.top, "BI-mission.md")
        self.addCleanup(setattr, missions, "file", missions.file)
        missions.file = lambda nn, held=None: mission
        self.addCleanup(setattr, ship.hook, "answering", ship.hook.answering)
        self.addCleanup(setattr, Words, "event", Words.event)
        n = iter(range(99))

        def push(mine: str, grant: str = "") -> str:
            """/8-ship push, called by the session, my last message MINE, its mission holding GRANT."""
            with open(mission, "w") as f:
                f.write(f"# BI\n\n{grant}\n")
            path = os.path.join(self.top, f"transcript-{next(n)}.jsonl")
            with open(path, "w") as f:
                f.write(json.dumps({"type": "user", "message": {"content": mine}}) + "\n")
            Words.event = {"session_id": "a-session", "transcript_path": path}
            ship.hook.answering = "PreToolUse"
            self.write("src/clean.py", f"x = {next(n)}\n")
            return self.ship("push")

        # Held: it saves, and the push comes to me.
        said = push("Don't push yet. Fix the test.", "A line saying Push: yours, mid-sentence.")
        self.assertIn("1 path successfully committed", said)
        self.assertTrue(said.endswith(ship.UNASKED), said)
        self.assertEqual((self.pushed, self.kept()), (0, 1))
        # Passes: my push word, the mission's own line, a red its push left, or /8-ship push I type.
        self.assertNotIn(ship.UNASKED, push("Fixed? Then push."))
        self.assertNotIn(ship.UNASKED, push("Fix the test.", "Push: yours"))
        with open(os.path.join(self.root, ship.TRIES), "w") as f:
            json.dump({"42": 1}, f)
        self.assertNotIn(ship.UNASKED, push("Fix the test."))
        self.assertEqual(self.pushed, 3)
        os.remove(os.path.join(self.root, ship.TRIES))
        ship.hook.answering = "UserPromptSubmit"
        self.write("src/clean.py", "x = 0\n")
        self.ship("push")
        self.assertEqual(self.pushed, 4)


    # Guards: a push word 500,000 bytes back, lost beyond the last 200,000 bytes read.
    def test_a_push_word_far_back_still_counts(self):
        path = os.path.join(self.top, "far.jsonl")
        filler = json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "x" * 1000}]}})
        with open(path, "w") as f:
            f.write(json.dumps({"type": "user", "message": {"content": "Fixed? Then push."}}) + "\n")
            f.write((filler + "\n") * 500)
        self.assertGreater(os.path.getsize(path), 500_000)
        self.assertTrue(ship.asked(path, r"\bpush\b"))
        # Only my last three messages count: three later ones push it out.
        with open(path, "a") as f:
            for word in ("ok", "fine", "thanks"):
                f.write(json.dumps({"type": "user", "message": {"content": word}}) + "\n")
        self.assertFalse(ship.asked(path, r"\bpush\b"))

    def quick(self, audit: str = "", away: str = "", lint: bool = True) -> None:
        """A project whose push reads three quick checks, each red unless left out."""
        self.with_lint()
        self.write("pnpm-lock.yaml", "x\n")
        run(self.root, "add", "-A")
        run(self.root, "commit", "-q", "-m", "Lock")
        run(self.root, "push", "-q")
        self.stub("LINT", ["sh", "-c", 'echo "red   · host · Lint · 7s"; echo "  file · src/a.ts"; exit 1', "sh"] if lint
                  else ["true"])
        self.stub("AUDIT", ["sh", "-c", audit or "exit 0", "sh"])
        self.stub("TAKE_AWAY", ["sh", "-c", away or "exit 0", "sh"])
        self.stub("writers", lambda files, session_id: {rel: "" for rel in files})
        self.write("src/a.ts", "export const a = 1;\n")

    # Guards: three stops one after another in eight minutes, each from a check lasting seconds.
    def test_three_quick_faults_are_told_in_one_answer(self):
        advisory = '{"advisories":{"1":{"module_name":"vite","severity":"high","title":"Path leak"}}}'
        applied = ("echo 'An applied database file changed: code/app/backend/migrations/001.sql. Put it back.'; "
                   "echo 'A deploy of these files needs my word: deploy and take away.'; exit 1")
        self.quick(f"echo '{advisory}'; exit 1", applied)
        said = self.ship("push")
        for line in ("red   · host · Lint · 7s", "vite high: Path leak",
                     "An applied database file changed: code/app/backend/migrations/001.sql",
                     "deploy and take away"):
            self.assertIn(line, said)
        self.assertTrue(said.startswith("Nothing was saved or pushed."), said)
        self.assertEqual((self.pushed, self.kept()), (0, 0))
        # No internet: the package check is named as not run, and holds nothing.
        self.fresh()
        self.quick("echo '[ERROR] fetch failed'; exit 1", lint=False)
        said = self.ship("push")
        self.assertEqual(self.pushed, 1)
        self.assertIn("The package check did not run", said)
        # Green: the take-away check's own ask still rides the answer.
        self.fresh()
        self.quick(away="echo 'Takes away: users.name'; "
                        "echo 'A deploy of these files needs my word: deploy and take away.'", lint=False)
        said = self.ship("push")
        self.assertEqual(self.pushed, 1)
        self.assertIn("deploy and take away", said)

    # Guards: a short code fault and an old database file edited, each found nineteen hours late.
    def test_a_job_line_fault_and_an_applied_database_file_hold_their_own_sessions_commit(self):
        mig, mig_ts = "code/app/backend/migrations/001.sql", "code/app/backend/migrations/002.ts"
        self.stub("JOBS", ["sh", "-c", 'echo "code/app/a.ts: no first line saying its job." >&2; exit 1', "sh"])
        self.stub("TAKE_AWAY", ["sh", "-c", f'echo "An applied database file changed: {mig}. Put it back."; '
                                f'echo "An applied database file changed: {mig_ts}. Put it back."; exit 1', "sh"])
        for name in (ship.JOB_FILE, ship.PROOF_FILE):
            self.write(name, "")
        run(self.root, "add", "-A")
        run(self.root, "commit", "-q", "-m", "Code")
        before = self.kept()
        self.write("code/app/a.ts", "export const a = 1;\n")
        self.write(mig, "alter table t add c int;\n")
        self.write(mig_ts, "// Adds c.\nexport const up = 1;\n")
        self.stub("writers", lambda files, session_id: {rel: "" for rel in files})
        said = self.ship("")
        self.assertEqual(said, "\n".join([
            "Nothing was saved.", ship.OWN_RED, "- code/app/a.ts: no first line saying its job.",
            f"- {mig}: {ship.APPLIED_WHY}", f"- {mig_ts}: {ship.APPLIED_WHY}"]))
        self.assertEqual(self.kept(), before)
        # The same faults in files another session wrote: this one's save goes, naming each.
        self.stub("writers", lambda files, session_id: {rel: "21" for rel in files})
        said = self.ship("")
        self.assertIn("successfully committed", said)
        self.assertIn(ship.PASSED, said)
        self.assertIn(f"- {mig}, session 21's", said)
        self.assertIn("- code/app/a.ts, session 21's", said)


class Building(unittest.TestCase):
    """Whose push waits for a building team."""

    # Guards: a team held by its own drive, or everyone held by a lead long gone.
    def test_a_teams_own_push_and_a_gone_lead_hold_nobody(self):
        import drive
        import plans
        import registry
        held = {"09": {"session_id": "s09"}, "40": {"session_id": "s40"}, "50": {"session_id": "s50"},
                "51": {"session_id": "s51"}, "03": {"session_id": "s03"}}
        for module, name, value in (
                (registry, "entries", lambda: held), (registry, "claude_records", lambda: {}),
                (registry, "pid_of", lambda record, live=None: 0 if record["session_id"] == "s40" else 7),
                (registry, "driver_of", lambda nn: "09" if nn in ("40", "50") else ""),
                (drive, "state", lambda nn: "running" if nn in ("40", "50") else ""),
                (plans, "owners", lambda held: {"51": ("50", "D1")})):
            self.addCleanup(setattr, module, name, getattr(module, name))
            setattr(module, name, value)
        self.assertEqual({nn: ship.building(f"s{nn}") for nn in held},
                         {"03": "50", "09": "", "40": "50", "50": "", "51": ""})


class Writers(unittest.TestCase):
    """What lib/transcripts.py reads a session as writing, by shell or across a handover, as the ship ties files."""

    FILES = {"walks/admin-console/a.md", "walks/web-console/b.md", "walks-old/c.md", "src/d.py"}

    # Guards: a folder deleted whole, tied to no session; a seat's half-done files riding a neighbour's ship
    # once it hands over; files tied to a session whose `rm` ran only in its own fix copy.
    def test_a_folder_deleted_whole_or_a_file_written_before_a_handover_stays_its_seats(self):
        root = transcripts.ROOT
        for cmd, hit in (
                (f"cd {root}-fix-05 && rm walks && cd {root} && ls walks/", set()),
                ("cd /tmp/elsewhere; rm -rf walks", set()),
                (f"cd ../{os.path.basename(root)}-fix-05; rm walks; cd - >/dev/null; ls walks", set()),
                ("cd walks && cd .. && rm -rf walks-old", {"walks-old/c.md"}),
                (f"cd /tmp/elsewhere && cd {root} && rm -rf walks-old", {"walks-old/c.md"}),
                ("rm -rf walks/admin-console", {"walks/admin-console/a.md"}),
                ("git rm -r -q walks/ && echo done", {"walks/admin-console/a.md", "walks/web-console/b.md"}),
                ("rm walks/admin-console/a.md", {"walks/admin-console/a.md"}),
                ("cp notes.md walks/", set()),
                ('grep -rn "git \\(add\\|rm\\)" . --exclude-dir=walks', set()),
                ("rm -rf ./walks-old", {"walks-old/c.md"}),
                ("rm -rf elsewhere/walks", set()),
                ("ls walks/", set())):
            self.assertEqual(transcripts.shell_writes(cmd, self.FILES), hit, cmd)
        # A seat handed over: its record names its newest session's transcript
        # alone, and its handover copy the one before.
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top)
        self.addCleanup(setattr, transcripts.registry, "WORK", transcripts.registry.WORK)
        transcripts.registry.WORK = os.path.join(top, "sessions")
        before, now = os.path.join(top, "before.jsonl"), os.path.join(top, "now.jsonl")
        with open(before, "w") as f:
            f.write('{"timestamp": "2026-12-04T20:00:00Z", "message": {"content": [{"type": "tool_use", '
                    '"name": "Write", "input": {"file_path": "%s/src/half.py"}}]}}\n' % transcripts.ROOT)
        open(now, "w").close()
        copies = os.path.join(top, "sessions", "07", "handovers")
        os.makedirs(copies)
        with open(os.path.join(copies, "1.md"), "w") as f:
            f.write(f"# 07-a-seat\n\nTranscript: {before}\nTurns: 1, from 20:00 to 20:00.\n")
        held = {"07": {"transcript": now}}
        self.assertEqual(transcripts.writers({"src/half.py", "src/other.py"}, "", held), {"src/half.py": "07"})


if __name__ == "__main__":
    unittest.main()
