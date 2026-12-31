#!/usr/bin/env python3
"""8-ship.py — the hook behind /8-ship: saves what should ship, and pushes on my word."""

import argparse
import contextlib
import fcntl
import fnmatch
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import gaps  # noqa: E402
import hook  # noqa: E402
import project  # noqa: E402
from commands import HELD, last_line  # noqa: E402

TRIGGER = "/8-ship"
BRANCH = project.BRANCH
TRAILER = project.TRAILER
# GitHub's Lint lines a push's changed paths pick, its base named after it.
LINT_FILE = os.path.join("code", "checks", "push-lint.ts")
LINT = ["node", LINT_FILE]
# What push-lint.ts writes under a red line, once per file its output names.
NAMES = "  file · "
# What a ship says when lint is red on files its session never wrote.
PASSED = "Lint is red on other sessions' files alone, so the ship went. GitHub reads its push red:"
# What a save reads of its own files, each tool handed them alone: Biome's style, and people's names.
STYLE = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lint-edit.py"), "red"]
NAMES_FILE = os.path.join("code", "checks", "names-check.ts")
NAMED = ["node", NAMES_FILE, "--files"]
OWN_RED = "Red in this session's own files:"
NAME_IT = "it names a person or a company. Name it by role or type."
# What a save reads of its own code files beside them: the job-line rules, and a database file already applied.
JOB_FILE = os.path.join("code", "checks", "job-lines.ts")
JOBS = ["node", JOB_FILE]
MIGRATION = re.compile(r"^code/[^/]+/backend/migrations/[^/]+$")
APPLIED = re.compile(r"^An applied database file changed: (\S+?)\.(?: |$)")
APPLIED_WHY = "the sandbox server already ran it. Put it back, and write a new file."
# The quick checks a push runs beside lint, each a command; the seconds the package check may take.
AUDIT = ["pnpm", "audit", "--json", "--fetch-retries=0"]
AUDIT_SECONDS = 10
TAKE_AWAY = ["node", os.path.join("code", "checks", "proof.ts"), "--take-away"]
TAKE_SECONDS = 60
AUDIT_RED = "pnpm audit names known faults in outside packages:"
TAKE_RED = "The take-away check is red:"
NOT_RUN = "The {what} did not run: {why}. It holds nothing."
NO_DEPLOY = "No deploy is recorded here"
# What a push says instead: nothing red leaves this Mac.
HELD_RED = "Lint is red on other sessions' files alone: this saves, and nothing goes to GitHub until it is green:"
# What opens each list of files a save left out, in its answer.
FLAGGED = "The secret scan flagged these, left out:"
SECRET_RED = "The secret scan is red."
STRAYS = ("New at the project's root, left out. A wanted one goes in by name: "
          "git add <its name>, then ship.")
OTHERS = "Left out, each for its own session's stop:"
# The way a left-out session's files get saved, by whether it works.
IDLE = "Session {nn} sits idle: its stop saves its files. A push needs them now → /8-ship {nn}."
WORKING = "Session {nn} works: its files wait for its own stop."
# What a save says of the files its code imports and it lacks: one it took, then why one holds it.
ALONG = "Taken too, as the saved code needs them:"
NEEDS = "{code} needs {file}, which {why}"
STALE = "{file} is gone, so the save needs the new {code}, which {why}"
SHARED = "They wrote {file}, which {why}"
WRITES = "session {nn} still writes. {way}"
NOWHERE = "no file here holds. Write it, or take its import out."
SCANNED = "the secret scan keeps out."
# One save at a time holds it, from its staging to its commit; one commit's publishes hold the other.
SAVE_LOCK = os.path.join(".claude", "state", "8-ship", "save.lock")
PUBLISH_LOCK = os.path.join(".claude", "state", "8-ship", "publish.lock")
# A red test an AfterShip hook names, and each file of it, once stripped.
RED_TEST, RED_FILE = "red · ", "file · "
# What its owner reads, typed into its pane.
THEIRS = ("Commit {sha} read a test red, in a file you wrote: {files}. {red} "
          "It is yours: weigh it, then fix it.")
# The check every Edit and Write passes, run again on what a ship saves: a shell write skips the hook.
LEAN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lean.py")
LEAN_RED = "lean.py is red on this session's own files. thinking.md's ceiling rules it:"
LEAN_PASSED = "lean.py is red on other sessions' files alone, so the ship went:"
# What a ship says with no scanner on this Mac.
NO_SCANNER = "gitleaks is not installed on this Mac. Install it: brew install gitleaks."

# The proof's own file, whose NOT_CODE names the folders holding no code.
PROOF_FILE = os.path.join("code", "checks", "proof.ts")
# What watches GitHub's checks once the push lands, and the line saying so.
WATCH = os.path.join(hook.ROOT, ".claude", "tools", "push-watch.py")
WATCHING = ("GitHub's checks are watched: a red, or a green to deploy, "
            "is typed here once they end.")
# Where the proof a push starts writes, one file per commit.
PUSHED_LOGS = os.path.join(".claude", "state", "proof", "pushes")
# My push word's run, the lock it holds while one goes, and what the ship says of it.
PUSH_RUN = os.path.join(hook.ROOT, ".claude", "tools", "push-run.py")
RUN_LOCK = os.path.join(".claude", "state", "8-ship", "push-run.lock")
PROVES = ("{sha} goes to GitHub now, by itself; you work on meanwhile. This Mac's own checks run beside "
           "GitHub's. A green push then deploys by itself. Red, you hear what follows.")
SENDS = "Nothing in {sha} is code to prove: it goes to GitHub now, by itself."
PROVING_LAST = "The last push still leaves this Mac: push again once it ends."
# Each session's reds, this Mac's and GitHub's, since its last green on
# GitHub, and how many one push word covers before its next push waits for
# my "push now".
TRIES = os.path.join(".claude", "state", "8-ship", "tries.json")
MOST = 3
SPENT = (f"This session's pushes read red {MOST} times since GitHub's last green. "
         "Bring me each red and its fix: only my \"push now\" sends it.")
# Each session's test files GitHub read red since its last green, and the box
# run tools/red-box.py kept on them: GitHub's shape, before the next push.
# A project without that tool has no box, so its push never waits for one.
REDS = os.path.join(".claude", "state", "8-ship", "reds.json")
BOX = os.path.join(".claude", "tools", "red-box.py")
UNBOXED = ("GitHub read red on {files}. The next push leaves once they pass in a stock Ubuntu box, "
           "on committed files: python3 .claude/tools/red-box.py {nn}. My \"push now\" sends it sooner.")
# Each push's own seconds here, its scan, lint and push: one line as it
# starts, one as it ends. 1100's Tests tab draws the push's bar from them.
SHIPS = os.path.join(".claude", "state", "8-ship", "ships")
# Each push's trip, one JSON line a push: what it added, and its clock's start.
TRIPS = os.path.join(".claude", "state", "8-ship", "trips")
# Each test run's start and length on this Mac, as code/checks/test-limit.ts logs them.
TEST_LOG = os.path.join(os.environ.get("TEST_LIMIT_DIR") or "/var/tmp/test-limit", "log")
# Each test file's seconds on GitHub, by lane, and the folder each lane's paths start from.
SLICE_FILE = os.path.join("code", "checks", "slice-times.ts")
SLICE_FROM = {"SLICE_TIMES": "code/backend", "DOCS_TIMES": "code/docs", "HOST_TIMES": ""}
# A test file past these seconds on GitHub is named: protocol-testing.md's limit.
SLOW = 30
# A deploy past these minutes, from my push word to my server, reads red.
RED_PAST = 15
# Where tools/push-watch.py keeps each push's GitHub verdict, as it types it.
WATCHED = os.path.join(".claude", "state", "push-watch", "log")
# A deploy's stages, in order, each with the fix a red line proposes for it.
FIXES = {
    "the ship": "shorten its scan and lint, in .claude/hooks/8-ship.py",
    "GitHub's checks": "deal the slowest slices onto more machines, in code/checks/lanes.ts",
    "the deploy's door": "fix the after-push proof's reds before the deploy, read in .claude/state/proof/pushes/",
    "the deploy": "shorten its slowest gate, in its folder's after.json",
}

# Why a push waits, each case by its words.
MY_WORD = "It goes sooner on my word alone: /8-ship push now."
NO_CODE = f"Nothing in it is code: it rides the next code push.\n{MY_WORD}"
BUILDING = "Session {lead}'s team still builds: this rides that team's push.\n" + MY_WORD
GOING = "GitHub still checks the last push, {sha}: push again once it ends.\n" + MY_WORD
# How many of my last messages "push now", or push, is looked for in.
ASKED = 3
# A negation just before a word of mine undoes it: "don't push".
NOT = r"(?<!n't )(?<!n’t )(?<!not )(?<!never )"
# The line in a mission file granting its session its own push.
GRANTED = re.compile(r"^[-*\s]*Push: yours\.?\s*$", re.M | re.I)
UNASKED = ("Not pushed: my last messages never say push, and your mission grants none. "
           "Your commit stays saved. The push is mine to start: never ask me for it, nor propose it.")


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", hook.ROOT, *args],
                          capture_output=True, text=True)


def git_on(files: list, *args: str) -> subprocess.CompletedProcess:
    """One git command over many paths, handed on stdin: no list is too long."""
    return subprocess.run(["git", "-C", hook.ROOT, *args, "--pathspec-from-file=-", "--pathspec-file-nul"],
                          input="\0".join(files), capture_output=True, text=True)


def gitleaks(*what: str) -> tuple:
    """Why gitleaks could not scan `what`, then each finding it made there."""
    if not shutil.which("gitleaks"):
        return NO_SCANNER, []
    config = os.path.join(hook.ROOT, ".gitleaks.toml")
    # Run from the root: gitleaks reads .gitleaksignore from where it runs.
    r = subprocess.run(["gitleaks", "git", "--redact", "--no-banner", "--log-level", "error",
                        *(["--config", config] if os.path.isfile(config) else []),
                        *what, "--report-format", "json", "--report-path", "-", "."],
                       cwd=hook.ROOT, capture_output=True, text=True)
    if r.returncode == 0:
        return "", []
    try:
        found = json.loads(r.stdout or "[]")
    except ValueError:
        found = []
    return ("", found) if found else (f"The secret scan failed: {last_line(r)}", [])


def scan(base: str) -> str:
    """What gitleaks flags in the commits after `base`, or ""."""
    failed, found = gitleaks(f"--log-opts={base}..HEAD")
    return failed or "\n".join(["The secret scan flagged:",
                                *(f"- {f['File']}, line {f['StartLine']}: {f['RuleID']}, in commit {f['Commit'][:8]}"
                                  for f in found)] if found else [])


def scan_staged() -> tuple:
    """Why the staged files could not be scanned, then each line gitleaks flags, by file."""
    # A committed secret stays in git's history, on a branch every session shares.
    failed, found = gitleaks("--pre-commit", "--staged")
    flagged = {}
    for f in found:
        flagged.setdefault(f["File"], []).append(f"- {f['File']}, line {f['StartLine']}: {f['RuleID']}")
    return failed, flagged


def changed(*options: str) -> list:
    """Every changed path with git status's two letters; a move is the path gone and the path new."""
    said = git(*options, "status", "--porcelain", "--no-renames", "--untracked-files=all", "-z").stdout
    return [(x[:2], x[3:]) for x in said.split("\0") if x]


def strays(found: list) -> set:
    """The new unstaged paths at the root whose first name git holds nothing under."""
    # A stray at the root rides no push unseen; a wanted one goes in by name, through git add.
    tops = git("ls-tree", "--name-only", "HEAD")
    if tops.returncode != 0:
        return set()
    held = set(tops.stdout.splitlines())
    return {path for state, path in found if state == "??" and path.split("/")[0] not in held}


def others(files: set, session_id: str) -> dict:
    """The running session that wrote each of `files`, where the shipping session did not."""
    # Half-done work waits for its own session's ship. An ended session's files ride:
    # left out, a push misses them and GitHub reads it red.
    # Imported here: every prompt runs this hook, and only a ship needs them.
    import registry
    import transcripts
    held, live = registry.entries(), registry.claude_records()
    mine = held.pop(me, {}) if (me := registry.number_of(session_id, held)) else {}
    return {file: nn for file, nn in transcripts.writers(files - transcripts.unsaved(files, me, mine), "", held).items()
            if registry.pid_of(held[nn], live)}


def idle(nn: str) -> bool:
    """Whether running session NN waits on me, its turn ended."""
    import registry
    import transcripts
    return transcripts.idle(registry.entries().get(nn, {}).get("transcript") or "")


def way(nn: str) -> str:
    """How session NN's left-out files get saved: its own stop, or /8-ship NN for a push while it sits idle."""
    return (IDLE if idle(nn) else WORKING).format(nn=nn)


def left(flagged: dict, stray: set, whose: dict) -> str:
    """What a save left out, as its answer says it, or ""."""
    return "\n".join([
        *([FLAGGED, *(line for file in sorted(flagged) for line in flagged[file])] if flagged else []),
        *([STRAYS, *(f"- {path}" for path in sorted(stray))] if stray else []),
        *([OTHERS, *(f"- {path}, session {whose[path]}'s" for path in sorted(whose)),
           *(way(nn) for nn in sorted(set(whose.values())))] if whose else [])])


def not_code() -> tuple:
    """The folders the proof's own NOT_CODE counts as no code, or none."""
    try:
        with open(os.path.join(hook.ROOT, PROOF_FILE)) as f:
            block = re.search(r"const NOT_CODE = \[(.*?)\];", f.read(), re.S)
    except OSError:
        return ()
    return tuple(re.findall(r'"([^"]+)"', block[1])) if block else ()


def changes_code(base: str, staged: bool = False) -> bool:
    """Whether the commits after `base`, and what is staged with `staged`, change code."""
    skip = not_code()
    paths = git("diff", "--name-only", *(("--cached", base) if staged else (f"{base}..HEAD",))).stdout.splitlines()
    return any(p and not (skip and p.startswith(skip)) for p in paths)


def writers(files: set, session_id: str):
    """Each of `files`' running writer: "" for the pushing session, else its number; None unknown."""
    # Unknown → None: nothing then says a red file is not the pushing session's own.
    # Imported here: every prompt runs this hook, and only a red lint needs them.
    import registry
    import transcripts
    held = registry.entries()
    me = registry.number_of(session_id, held)
    if not me or not os.path.isfile(held[me].get("transcript") or ""):
        return None
    # The pushing session is read first: its claim wins.
    return {file: "" if nn == me else nn
            for file, nn in transcripts.writers(files, me, held).items()}


def judged(said: str, named: set, session_id: str) -> tuple:
    """SAID, when the shipping session wrote one of the red files NAMED, else the line letting it go."""
    # A red holds only its own session: one on files the shipping session never wrote lets it go.
    whose = writers(named, session_id)
    if whose is None or "" in whose.values():
        return said, ""
    return "", "\n".join([PASSED, *(
        f"- {file}, " + (f"session {whose[file]}'s" if file in whose else "no running session's")
        for file in sorted(named))])


def own_red(paths: list, session_id: str) -> tuple:
    """Why a save's own files hold it, then what it says of a save it lets go, each "" when silent."""
    # One session's files compile only beside its team's, so the whole check waits for the push.
    styled = subprocess.run([*STYLE, *paths], cwd=hook.ROOT, capture_output=True, text=True).stdout.splitlines()
    red = {(file, f"- {file}: `node_modules/.bin/biome check {file}` shows why.") for file in styled}
    if os.path.isfile(os.path.join(hook.ROOT, NAMES_FILE)):
        try:
            r = subprocess.run(NAMED, cwd=hook.ROOT, input="\n".join(paths), capture_output=True, text=True)
        except FileNotFoundError:
            return f"The names check did not run: {NAMED[0]} is not installed.", ""
        if r.returncode and not r.stdout.strip():
            return f"The names check failed: {last_line(r)}", ""
        for hit in r.stdout.splitlines():
            file, _, line = hit.rpartition(":")
            red.add((file, f"- {file}, line {line}: {NAME_IT}"))
    code = [path for path in paths if path.startswith("code/")]
    if code and os.path.isfile(os.path.join(hook.ROOT, JOB_FILE)):
        try:
            r = subprocess.run([*JOBS, *code], cwd=hook.ROOT, capture_output=True, text=True)
        except FileNotFoundError:
            return f"The job line check did not run: {JOBS[0]} is not installed.", ""
        if r.returncode and not r.stderr.strip():
            return f"The job line check failed: {last_line(r)}", ""
        for hit in r.stderr.splitlines():
            file, _, why = hit.partition(": ")
            if why:
                red.add((file, f"- {hit}"))
    moved = [path for path in paths if MIGRATION.match(path)]
    if moved and os.path.isfile(os.path.join(hook.ROOT, PROOF_FILE)):
        try:
            r = subprocess.run(TAKE_AWAY, cwd=hook.ROOT, capture_output=True, text=True, timeout=TAKE_SECONDS)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            r = None
        for hit in r.stdout.splitlines() if r else []:
            if (found := APPLIED.match(hit)) and found.group(1) in moved:
                red.add((found.group(1), f"- {found.group(1)}: {APPLIED_WHY}"))
    if not red:
        return "", ""
    return judged("\n".join([OWN_RED, *(said for _, said in sorted(red))]), {file for file, _ in red}, session_id)


def lint(base: str, session_id: str) -> tuple:
    """Why lint holds the push, then what it says of one it lets go, each "" when silent."""
    # No test runs here: the tests run after the push.
    if not os.path.isfile(os.path.join(hook.ROOT, LINT_FILE)) or not changes_code(base, staged=True):
        return "", ""
    try:
        r = subprocess.run([*LINT, base, "staged"], cwd=hook.ROOT, capture_output=True, text=True)
    except FileNotFoundError:
        return f"Lint did not run: {LINT[0]} is not installed.", ""
    if r.returncode == 0:
        return "", ""
    said = "\n".join(x for x in r.stdout.splitlines() if not x.startswith("green ")) \
        or f"Lint failed: {last_line(r)}"
    reds = []  # each red line's files
    for x in r.stdout.splitlines():
        if x.startswith("red "):
            reds.append([])
        elif x.startswith(NAMES) and reds:
            reds[-1].append(x[len(NAMES):])
    if not reds or not all(reds):
        return said, ""
    return judged(said, {file for red in reds for file in red}, session_id)


def lean(paths: list, session_id: str) -> tuple:
    """Why lean.py holds the ship, then what it says of a ship it lets go, each "" when silent."""
    spec = importlib.util.spec_from_file_location("lean", LEAN_FILE)
    check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)
    found = {}  # each breach, and the shipped files holding it
    for rel in paths:
        if not (rel in check.SHARED[0] or fnmatch.fnmatch(rel, check.SKILL[0])):
            continue
        try:
            with open(os.path.join(hook.ROOT, rel), encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        for said in check.ceilings(hook.ROOT, {rel: text}):
            found.setdefault(said, set()).add(rel)
    if not found:
        return "", ""
    lines = [f"- {said}" for said in sorted(found)]
    whose = writers({rel for files in found.values() for rel in files}, session_id)
    if whose is None or "" in whose.values():
        return "\n".join([LEAN_RED, *lines]), ""
    named = sorted({rel for files in found.values() for rel in files})
    return "", "\n".join([LEAN_PASSED, *(
        f"- {rel}, " + (f"session {whose[rel]}'s" if rel in whose else "no running session's") for rel in named)])


def watch(sha: str, session_id: str, code: bool) -> str:
    """Hands GitHub's checks on `sha` to tools/push-watch.py, and says so, or ""."""
    if not os.path.isdir(os.path.join(hook.ROOT, ".github", "workflows")) \
            or not os.path.isfile(WATCH):
        return ""
    # Imported here: every prompt runs this hook, and only a push needs them.
    import panes
    import registry
    nn = registry.number_of(session_id) or "--"
    subprocess.Popen([sys.executable, WATCH, sha, nn, panes.me(), "code" if code else "no-code"],
                     cwd=hook.ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)
    return WATCHING


def kept(how: str, session_id: str, began: float = 0, why: str = "") -> None:
    """Keeps one line of this push in SHIPS, for 1100's Tests tab."""
    import registry
    path = os.path.join(hook.ROOT, SHIPS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    took = f"{round(time.time() - began)}s · " if began else ""
    with open(path, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} · {how} · {took}"
                f"session {registry.number_of(session_id) or '--'} · pid {os.getpid()}"
                f"{' · ' + why if why else ''}\n")


def reason(held: str) -> str:
    """Why the scan or lint held a push, in one short line; its whole words go to the chat."""
    lines = held.splitlines()
    flagged = [x.removeprefix("- ").split(",")[0] for x in lines if x.startswith("- ")]
    if lines and lines[0].startswith("The secret scan flagged") and flagged:
        more = f" and {len(flagged) - 1} more" if len(flagged) > 1 else ""
        return f"the secret scan flagged {os.path.basename(flagged[0])}{more}"
    red = next((m.group(1) for x in lines if (m := re.match(r"red\s+· (.+?)(?: · \d+s)?$", x))), "")
    file = next((x[len(NAMES):].strip() for x in lines if x.startswith(NAMES)), "")
    if red:
        return f"lint red on {os.path.basename(file)}" if file else f"lint red: {red}"
    return (lines[0] if lines else "held")[:120]


def push_run(sha: str, session_id: str, code: bool, began: float) -> None:
    """Starts tools/push-run.py on `sha`, left running alone."""
    # The session's Claude rides along: the proof outlives this hook, and names the session by it.
    env = {**os.environ, "PROOF_ABOVE": os.environ.get("CLAUDE_PID") or str(os.getppid())}
    subprocess.Popen([sys.executable, PUSH_RUN, sha, session_id, "code" if code else "no-code", str(began)],
                     cwd=hook.ROOT, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)


def going() -> bool:
    """Whether a push run holds RUN_LOCK now."""
    try:
        fd = os.open(os.path.join(hook.ROOT, RUN_LOCK), os.O_RDWR)
    except OSError:
        return False
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return True
    finally:
        os.close(fd)
    return False


def tries() -> dict:
    """Each session's reds on this Mac since its last green push."""
    try:
        with open(os.path.join(hook.ROOT, TRIES)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def counted(nn: str, red: bool) -> int:
    """Session NN's reds since its last green push: one more on a red, none once green."""
    got = tries()
    got[nn] = got.get(nn, 0) + 1 if red else 0
    path = os.path.join(hook.ROOT, TRIES)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(got, f)
    if not red:
        kept_reds = reds()
        if kept_reds.pop(nn, None) is not None:
            keep_reds(kept_reds)
    return got[nn]


def reds() -> dict:
    """REDS: each session's red test files, and its last box run, {"sha", "green"}."""
    try:
        with open(os.path.join(hook.ROOT, REDS)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def keep_reds(got: dict) -> None:
    path = os.path.join(hook.ROOT, REDS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(got, f, indent=1)


def red_files(nn: str, files: list) -> None:
    """Session NN's test files among FILES, GitHub read red: kept beside its earlier ones, its box run dropped."""
    got = reds()
    tests = sorted(set(got.get(nn, {}).get("files", [])) | {f for f in files if f.endswith(".test.ts")})
    if tests:
        got[nn] = {"files": tests}
        keep_reds(got)


def boxed(nn: str, sha: str, green: bool) -> None:
    """Session NN's red test files, run in the box on commit SHA: green or not."""
    got = reds()
    if nn in got:
        got[nn]["box"] = {"sha": sha, "green": green}
        keep_reds(got)


def unboxed(nn: str, sha: str) -> str:
    """Why session NN's push of SHA waits for the box, or "" once its red files passed there on SHA, or no box exists."""
    got = reds().get(nn, {})
    if not os.path.isfile(os.path.join(hook.ROOT, BOX)):
        return ""
    if not got.get("files") or got.get("box") == {"sha": sha, "green": True}:
        return ""
    return UNBOXED.format(files=", ".join(got["files"]), nn=nn)


def asked(transcript: str, pattern: str) -> bool:
    """Whether one of my last ASKED messages in a session matches PATTERN, never negated."""
    import transcripts

    def said_in(records: list) -> list:
        return [x for d in records if d.get("type") in ("user", "attachment") and (x := transcripts.mine(d))]

    said = said_in(transcripts.back(transcript, lambda records: len(said_in(records)) >= ASKED)) if transcript else []
    return any(re.search(NOT + pattern, x, re.I) for x in said[-ASKED:])


def asked_now(transcript: str) -> bool:
    """Whether one of my last ASKED messages in a session says "push now"."""
    return asked(transcript, r"\bpush(?: it| this| that| them)? now\b")


def granted(session_id: str) -> bool:
    """Whether the shipping session's mission file holds GRANTED."""
    import missions
    nn = seat(session_id)
    path = missions.file(nn) if nn else ""
    try:
        with open(os.path.join(hook.ROOT, path)) as f:
            return bool(GRANTED.search(f.read()))
    except OSError:
        return False


def may_push(event: dict) -> bool:
    """Whether a session's /8-ship push may push: my word, its mission's grant, or its last red."""
    # The push is mine to start; my one word covers each fix until green.
    return (asked(str(event.get("transcript_path") or ""), r"\bpush\b") or granted(event.get("session_id", ""))
            or tries().get(seat(event.get("session_id", "")) or "--", 0) > 0)


def building(session_id: str) -> str:
    """The lead of a team still building that the pushing session is not part of, or ""."""
    import drive
    import plans
    import registry
    held = registry.entries()
    me = registry.number_of(session_id, held) or ""
    mine = {me, plans.owners(held).get(me, ("",))[0]}
    live = registry.claude_records()
    return next((nn for nn in sorted(held) if drive.state(nn) == "running" and registry.pid_of(held[nn], live)
                 and nn not in mine and not (me and registry.driver_of(nn) == me)), "")


def minutes():
    """tools/github-minutes.py, loaded, or None where the project counts none."""
    path = os.path.join(hook.ROOT, ".claude", "tools", "github-minutes.py")
    if not project.MINUTES["allowance"] or not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location("github_minutes", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def hold(code: bool, session_id: str, now: bool) -> tuple:
    """Why a push waits, then its cost and the minutes left, each "" when silent."""
    # Every push spends GitHub's minutes, and many end red. My "push now" passes every case.
    if not now and not code:
        return NO_CODE, ""
    if not now and (lead := building(session_id)):
        return BUILDING.format(lead=lead), ""
    if not (tool := minutes()):
        return "", ""
    try:
        got = tool.read("@{u}")
    except tool.Unread as e:
        said = f"GitHub's minutes were not read: {e}"
        return ("", said) if now else (f"{said}\n{MY_WORD}", "")
    if not now and got["going"]:
        return GOING.format(sha=got["going"][0][:8]), tool.said(got)
    if not now and got["left"] < project.MINUTES["floor"]:
        return f"Under {project.MINUTES['floor']} GitHub minutes are left.\n{MY_WORD}", tool.said(got)
    return "", tool.said(got)


def seat(session_id: str) -> str:
    """The shipping session's number, or "" when it has none."""
    import registry
    return registry.number_of(session_id) or ""


def landed(taken: list, session_id: str, taking: str) -> str:
    """Deletes each winner whose build this save lands, and says so in one line, or ""."""
    import prototypes
    gone = prototypes.landed({seat(session_id), taking}, [path for _, path in taken])
    return f"Build landed: winner {', '.join(gone)} deleted." if gone else ""


def stamp(at: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(at))


def moment(said: str) -> float:
    return time.mktime(time.strptime(said, "%Y-%m-%d %H:%M:%S"))


TEST_FILE = re.compile(r"\.test\.[cm]?[jt]sx?$")
A_TEST = re.compile(r"\s*(?:test|it)\(")


def tests_moved(base: str, head: str) -> tuple:
    """The tests, then the test files, each as (added, removed), from `base` to `head`."""
    files = [0, 0]
    for x in git("diff", "--name-status", "--no-renames", f"{base}..{head}").stdout.splitlines():
        state, _, path = x.partition("\t")
        if state in ("A", "D") and TEST_FILE.search(path):
            files[state == "D"] += 1
    tests = [0, 0]
    for x in git("diff", "--no-renames", "-U0", f"{base}..{head}", "--", ":(glob)**/*.test.*").stdout.splitlines():
        if x[:1] in ("+", "-") and x[:3] not in ("+++", "---") and A_TEST.match(x[1:]):
            tests[x[0] == "-"] += 1
    return tuple(tests), tuple(files)


def test_runs():
    """The test limit's log: when it begins, then each run's who, start and end; None without it."""
    try:
        with open(TEST_LOG) as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    first, runs, started = None, [], {}
    for x in lines:
        p = x.split(" · ")
        try:
            at = moment(p[0])
        except ValueError:
            continue
        first = at if first is None else first
        if len(p) < 3:
            continue
        if p[1] == "kept" and (m := re.search(r" · (\d+)s · ", x)):
            runs.append((p[2], at - int(m[1]), at))
        elif p[1] == "starts":
            started.setdefault(p[2], []).append(at)
        elif p[1] == "ends" and started.get(p[2]):
            runs.append((p[2], started[p[2]].pop(0), at))
    return (first, runs) if first is not None else None


def last_push() -> str:
    """When the last push landed, as SHIPS keeps it, or ""."""
    try:
        with open(os.path.join(hook.ROOT, SHIPS)) as f:
            lines = f.read().splitlines()
    except OSError:
        return ""
    return next((x.split(" · ")[0] for x in reversed(lines) if " · pushed " in x), "")


def slow_files():
    """Each test file past SLOW seconds on GitHub, with its seconds; None without slice-times.ts."""
    try:
        with open(os.path.join(hook.ROOT, SLICE_FILE)) as f:
            text = f.read()
    except OSError:
        return None
    found = {}
    for name, block in re.findall(r"export const (\w+): Record<string, number> = \{(.*?)\};", text, re.S):
        if name in SLICE_FROM:
            for path, seconds in re.findall(r'"([^"]+)":\s*(\d+)', block):
                if int(seconds) > SLOW:
                    found[os.path.normpath(os.path.join(SLICE_FROM[name], path))] = int(seconds)
    return found


def trip(base: str, sha: str, session_id: str, began: float, code: bool) -> str:
    """Keeps this push's line in TRIPS, and says what a push changing code adds, or ""."""
    # Its clock starts at my push word: a session's building tests before it never count.
    # Test files and test minutes otherwise grow with nobody seeing either.
    since, log, nn = last_push(), test_runs(), seat(session_id)
    kept_line = {"pushed": stamp(time.time()), "commit": sha, "session": nn, "began": stamp(began)}
    said = ""
    if code:
        tests, files = tests_moved(base, sha)
        mac = None
        if log and since and log[0] <= moment(since):
            took = [e - s for _, s, e in log[1] if s >= moment(since)]
            mac = [len(took), round(sum(took) / 60)]
        slow = slow_files()
        changed = set(git("diff", "--name-only", "--no-renames", f"{base}..{sha}").stdout.splitlines())
        mine = sorted(p for p in slow or {} if p in changed)
        kept_line.update(tests=list(tests), files=list(files), mac=mac, slow={p: slow[p] for p in mine})
        here = f"{mac[1]}, in {count(mac[0], 'run')}" if mac else "unknown"
        if slow is None:
            far = f"Test files past {SLOW} seconds on GitHub: unknown."
        else:
            far = (f"{count(len(slow), 'test file')} pass{'es' if len(slow) == 1 else ''} {SLOW} seconds on GitHub; "
                   + (f"this push changes {len(mine)} of them: " + "; ".join(f"{p}, {slow[p]} s" for p in mine)
                      if mine else "this push changes none of them") + ".")
        said = (f"Tests: {tests[0]} added, {tests[1]} removed; test files: {files[0]} added, {files[1]} removed. "
                f"Test minutes on this Mac since the last push: {here}. {far}")
    path = os.path.join(hook.ROOT, TRIPS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(kept_line) + "\n")
    return said


def deployed(sha: str, folder: str) -> str:
    """The deploy's one line once my server runs `sha`, from the deploy's own `folder`."""
    def read(name: str) -> dict:
        try:
            with open(os.path.join(folder, name)) as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def holds(older: str, newer: str) -> bool:
        return git("merge-base", "--is-ancestor", older, newer).returncode == 0
    before = read("before.json").get("commit", "")
    after = os.path.join(folder, "after.json")
    served = os.path.getmtime(after) if os.path.isfile(after) else time.time()
    try:
        with open(os.path.join(hook.ROOT, TRIPS)) as f:
            trips = [json.loads(x) for x in f.read().splitlines() if x.strip()]
    except (OSError, ValueError):
        trips = []
    ours = [t for t in trips if holds(t["commit"], sha) and not (before and holds(t["commit"], before))]
    if not ours:
        return f"The deploy of {sha[:8]}: its minutes are unknown, as no push of it was kept."
    first = min(ours, key=lambda t: t["pushed"])
    green = None
    try:
        with open(os.path.join(hook.ROOT, WATCHED)) as f:
            green = next((moment(x.split(" · ")[0]) for x in f.read().splitlines()
                          if f" · {first['commit'][:8]} · " in x and "successfully passed" in x), None)
    except OSError:
        pass
    door = None
    for name in os.listdir(folder):
        if re.fullmatch(r"door-\d+\.log", name):
            with open(os.path.join(folder, name)) as f:
                if "The deploy may go" in f.read():
                    door = max(door or 0, os.path.getmtime(os.path.join(folder, name)))
    began = moment(first["began"])
    stages = []  # each stage's names, then its start
    for name, at in (("the ship", began), ("GitHub's checks", moment(first["pushed"])),
                     ("the deploy's door", green), ("the deploy", door)):
        if at is None and stages:
            stages[-1][0].append(name)
        elif at is not None:
            stages.append([[name], at])
    took = [(names, (end - at) / 60) for (names, at), end in zip(stages, [s[1] for s in stages[1:]] + [served])]
    minutes = round((served - began) / 60)
    if before:
        tests = tests_moved(before, sha)[0]
        moved = f"Tests: {tests[0]} added, {tests[1]} removed."
    else:
        moved = "Tests: unknown."
    span = f"from your push word, at {stamp(began)[11:16]}, to your server, at {stamp(served)[11:16]}"
    if minutes <= RED_PAST:
        return f"The deploy of {sha[:8]} took {minutes} minutes, {span}. {moved}"
    names, slowest = max(took, key=lambda x: x[1])
    fix = FIXES[names[0]]
    if names[0] == "the deploy" and (gates := read("after.json").get("gates")):
        gate = max(gates, key=gates.get)
        fix += f": {gate}, {gates[gate]} s"
    return (f"Red: the deploy of {sha[:8]} took {minutes} minutes, past {RED_PAST}, {span}. {moved} "
            f"Slowest: {' and '.join(names)}, {round(slowest)} minutes. Proposed fix: {fix}.")


def message(lines: list) -> str:
    """A commit message built from the change itself."""
    # No model reads this diff, so the message states what moved, not what it means.
    areas, added, changed, deleted = [], 0, 0, 0
    for code, path in lines:
        top = path.split("/")[0]
        if top not in areas:
            areas.append(top)
        if "D" in code:
            deleted += 1
        elif "?" in code or "A" in code:
            added += 1
        else:
            changed += 1

    where = ", ".join(areas[:3]) + (" and more" if len(areas) > 3 else "")
    counts = [f"{n} {w}" for n, w in
              ((added, "added"), (changed, "changed"), (deleted, "deleted")) if n]
    return f"Ship {where}\n\n{', '.join(counts)}.\n\n{TRAILER}\n"


def count(n: int, thing: str) -> str:
    """`1 path`, `2 paths`. A sentence reads wrong with the plural always on."""
    return f"{n} {thing}" if n == 1 else f"{n} {thing}s"


def since_export() -> str:
    """How many layer files changed since the last export, its refusal, or ""."""
    path = os.path.join(hook.ROOT, ".claude", "tools", "export.py")
    if not os.path.isfile(path):
        return ""
    try:
        spec = importlib.util.spec_from_file_location("export", path)
        export = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(export)
        n = len(export.changes()[1])
    except Exception as e:
        return str(e) if type(e).__name__ == "Refused" else ""
    return f"{count(n, 'layer file')} changed since the last export." if n else \
        "No layer file changed since the last export."


def count_roads() -> None:
    """Keeps how many saves each road lacks, for 1100, through lib/roads.py; never stops the ship."""
    # The almanac's stale flows take seconds to count, so that count runs unwatched.
    import roads
    try:
        roads.counted()
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "recount"], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def needs_me() -> str:
    """Each road reading red, one line each, for the ship's answer."""
    import roads
    return "\n".join(f"Needs you · {r['line']}" for r in roads.stand()
                     if r["colour"] == "red" and r["lacks"] is not None)


def publish(commit: str) -> str:
    """What the project's AfterShip hooks say of COMMIT, run once the publish before it ended."""
    if not project.HOOKS.get("AfterShip"):
        return ""
    event = {"hook_event_name": "AfterShip", "commit": git("rev-parse", commit).stdout.strip(),
             "paths": [x for x in git("show", "--name-only", "--format=", commit).stdout.splitlines() if x]}
    with turn(PUBLISH_LOCK):
        r = subprocess.run([sys.executable, os.path.join(hook.ROOT, ".claude", "hooks", "own-hooks.py")],
                           input=json.dumps(event), capture_output=True, text=True)
    return "\n".join(x.strip() for x in (r.stdout or r.stderr).splitlines() if x.strip())


def publish_alone() -> None:
    """Starts HEAD's publishes, left running alone: each road keeps its own word, and 1100 shows a red."""
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "publish", git("rev-parse", "HEAD").stdout.strip()],
                     cwd=hook.ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)


def tell(after: str, commit: str) -> None:
    """Types each red test the AfterShip lines name into the pane of the session that wrote its files."""
    # No session is troubled by a red it did not write.
    reds = []
    for x in after.splitlines():
        if x.startswith(RED_TEST):
            reds.append((x[len(RED_TEST):], []))
        elif x.startswith(RED_FILE) and reds:
            reds[-1][1].append(x[len(RED_FILE):])
    if not reds:
        return
    import panes
    import transcripts
    for nn, got in transcripts.owned(reds, "")[0].items():
        files = ", ".join(sorted({file for _, named in got for file in named}))
        # One line: a newline in a pane presses Return.
        if pane := panes.pane_of(nn):
            panes.say(pane, THEIRS.format(sha=commit[:8], files=files, red=" ".join(f"Red: {line}" for line, _ in got)))


def agenda_copy() -> str:
    """The line tools/agenda-copy.py says as it copies my agenda, or ""; never stops the ship."""
    path = os.path.join(hook.ROOT, ".claude", "tools", "agenda-copy.py")
    if not os.path.isfile(path):
        return ""
    r = subprocess.run([sys.executable, path], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else f"My agenda's copy failed: {last_line(r)}"


@contextlib.contextmanager
def turn(lock: str = SAVE_LOCK):
    """Holds LOCK, once each run before this one has let it go."""
    # Every session stages in git's one index: two saves at once empty or carry each other's commit.
    path = os.path.join(hook.ROOT, lock)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


@contextlib.contextmanager
def apart():
    """Git's index and each new object kept in a folder of their own, gone at the end: a dry reading leaves nothing."""
    index, objects = (os.path.join(hook.ROOT, git("rev-parse", "--git-path", name).stdout.strip())
                      for name in ("index", "objects"))
    with tempfile.TemporaryDirectory() as aside:
        own_index, own_objects = os.path.join(aside, "index"), os.path.join(aside, "objects")
        os.makedirs(own_objects)
        # Its date is kept: git reads a file as unchanged by it.
        shutil.copy2(index, own_index)
        os.environ.update(GIT_INDEX_FILE=own_index, GIT_OBJECT_DIRECTORY=own_objects,
                          GIT_ALTERNATE_OBJECT_DIRECTORIES=objects)
        try:
            yield
        finally:
            for name in ("GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"):
                os.environ.pop(name, None)


def stage(found: list, skip: set) -> list:
    """Stages each of `found` outside `skip`, and unstages each inside it; returns what is staged."""
    if back := [path for state, path in found if path in skip and state[0] not in " ?"]:
        git_on(back, "reset", "-q")
    taken = [(state, path) for state, path in found if path not in skip]
    if mine := [path for state, path in taken if state == "??" or state[1] != " "]:
        git_on(mine, "add", "-A")
    return taken


def beside(cmd: list, needs: str):
    """CMD started beside the other checks when the project holds NEEDS: a Popen, the line saying why not, or None."""
    if not os.path.isfile(os.path.join(hook.ROOT, needs)):
        return None
    try:
        run = subprocess.Popen(cmd, cwd=hook.ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except FileNotFoundError:
        return f"{cmd[0]} is not installed"
    run.began = time.time()
    return run


def joined(run, seconds: int) -> tuple:
    """(a started check's output, its exit code), or ("", the line saying why it never ended) when it did not."""
    try:
        out, _ = run.communicate(timeout=max(1, seconds - (time.time() - run.began)))
    except subprocess.TimeoutExpired:
        run.kill()
        run.communicate()
        return "", f"it gave no answer in {seconds} seconds"
    return out, run.returncode


def audited(run) -> tuple:
    """What pnpm audit holds the push for, then what it says of itself when it did not run, each "" when silent."""
    if run is None:
        return "", ""
    if isinstance(run, str):
        return "", NOT_RUN.format(what="package check", why=run)
    out, code = joined(run, AUDIT_SECONDS)
    try:
        found = json.loads(out)["advisories"].values()
    except (ValueError, KeyError, TypeError, AttributeError):
        return "", NOT_RUN.format(what="package check", why=code if isinstance(code, str) else "no answer, no internet?")
    lines = [f"- {x.get('module_name')} {x.get('severity')}: {x.get('title')}" for x in found]
    return ("\n".join([AUDIT_RED, *lines]) if lines else ""), ""


def taken_away(run, session_id: str) -> tuple:
    """What the take-away check holds the push for, what it lets go, and what it says, each "" when silent."""
    if run is None:
        return "", "", ""
    if isinstance(run, str):
        return "", "", NOT_RUN.format(what="take-away check", why=run)
    out, code = joined(run, TAKE_SECONDS)
    if isinstance(code, str):
        return "", "", NOT_RUN.format(what="take-away check", why=code)
    said = out.strip()
    if code == 0:
        return "", "", said if "deploy and take away" in said else ""
    if said.startswith(NO_DEPLOY):
        return "", "", NOT_RUN.format(what="take-away check", why="no deploy is recorded here")
    named = {found.group(1) for line in said.splitlines() if (found := APPLIED.match(line))}
    held, passed = judged(f"{TAKE_RED}\n{said}", named, session_id) if named else (f"{TAKE_RED}\n{said}", "")
    return held, passed, ""


def needed(pair: tuple, states: dict) -> str:
    """The unsaved file closing the gap PAIR, (code, file it imports), or "" when none does."""
    code, file = pair
    if file in states and os.path.isfile(os.path.join(hook.ROOT, file)):
        return file
    # A file gone from disk is no more imported by its reader's own unsaved lines.
    if states.get(code, "  ")[1] == " ":
        return ""
    try:
        with open(os.path.join(hook.ROOT, code), "rb") as f:
            still = {os.path.normpath(os.path.join(os.path.dirname(code), name)) for name in gaps.imports(f.read())}
    except OSError:
        still = set()
    return "" if file in still else code


def writing(files: set, session_id: str, done: set = frozenset()) -> dict:
    """The other running session, none of DONE, holding unsaved lines in each of `files`."""
    # others() names a session whose lines are long saved: it leaves a file out, and never holds a save.
    import registry
    import transcripts
    held, live = registry.entries(), registry.claude_records()
    me = registry.number_of(session_id, held)
    return {file: nn for nn in sorted(held, reverse=True)
            if files and nn != me and nn not in done and registry.pid_of(held[nn], live)
            for file in transcripts.unsaved(files, nn, held[nn])}


def whole(taken: list, session_id: str, flagged: dict, done: set = frozenset()) -> tuple:
    """TAKEN, staged, grown by each file its code imports and nobody still writes; those files; why it is not whole."""
    along = []
    if not any(gaps.FILE.search(path) for _, path in taken):
        return taken, along, ""
    had = gaps.tree(hook.ROOT, "HEAD") if git("rev-parse", "-q", "--verify", "HEAD").returncode == 0 else {}
    while True:
        states = {path: state for state, path in changed()}
        # git add -N lists a file and holds none of it.
        holds = {path: one for path, one in gaps.staged(hook.ROOT).items() if states.get(path) != " A"}
        said = gaps.read(hook.ROOT, had, holds)
        before, now = gaps.missing(had, said), gaps.missing(holds, said)
        # A gap older than this save never holds it, its reader moved or not.
        moved = {to for code, to in before if code not in holds}
        now = {pair for pair in now - before if pair[1] not in moved}
        if now:
            # A file git never takes, as a build's own output, is no gap. Nor is one saved under a linked folder.
            out = subprocess.run(["git", "-C", hook.ROOT, "check-ignore", "--stdin", "-z"], capture_output=True,
                                 input="\0".join(sorted({to for _, to in now})), text=True).stdout.split("\0")
            now = {pair for pair in now if pair[1] not in out
                   and (pair[1] in states or not os.path.isfile(os.path.join(hook.ROOT, pair[1])))}
        if not now:
            return taken, along, ""
        wants = {pair: needed(pair, states) for pair in now}
        whose = writing({file for file in wants.values() if file and file not in flagged}, session_id, done)
        held = {}  # each file this save lacks and cannot take: its one line
        for (code, file), need in sorted(wants.items()):
            why = (NOWHERE if not need else SCANNED if need in flagged
                   else WRITES.format(nn=whose[need], way=way(whose[need])) if need in whose else "")
            if why:
                held.setdefault(need or file, (STALE if need == code else NEEDS).format(code=code, file=file, why=why))
        more = sorted(set(wants.values()))
        if not held and (added := git_on(more, "add", "-A")).returncode:
            held = {"": f"git could not take {', '.join(more)}: {last_line(added)}"}
        if held:
            return taken, along, "\n".join(held[file] for file in sorted(held))
        taken, along = taken + [(states[file], file) for file in more], along + more


def save(taken: list, session_id: str, base: str = "HEAD", done: set | None = None, dry: bool = False) -> tuple:
    """Scans, completes, checks and commits `taken`, staged: (what went, what was flagged, notes, lint's, what held it).

    DONE, the idle sessions a stop of several names, hold no file back, and one flagged file then holds the whole save.
    DRY, it stops short of the commit alone."""
    failed, flagged = scan_staged() if taken else ("", {})
    if flagged:
        git_on(sorted(flagged), "reset", "-q")
        taken = [(state, path) for state, path in taken if path not in flagged]
    taken, along, lacks = (taken, [], "") if failed else whole(taken, session_id, flagged, done or set())
    if along and not lacks:
        # What it took is scanned too: a secret there holds the save.
        failed, more = scan_staged()
        if more:
            flagged = flagged | more
            git_on(sorted(more), "reset", "-q")
            taken = [(state, path) for state, path in taken if path not in more]
            lacks = whole(taken, session_id, flagged, done or set())[2]
    # A push starts every quick check at once, and tells each red together.
    quick = {}
    if base != "HEAD" and not failed and changes_code(base, staged=True):
        quick = {"audit": beside(AUDIT, "pnpm-lock.yaml"), "away": beside(TAKE_AWAY, PROOF_FILE)}
    leaned, noted = ("", "") if failed else lean([path for state, path in taken if "D" not in state], session_id)
    linted, passed = "", ""
    if not failed:
        if base != "HEAD":
            linted, passed = lint(base, session_id)
        elif (mine := [path for state, path in taken if "D" not in state]) and not leaned:
            linted, passed = own_red(mine, session_id)
    packages, no_audit = audited(quick["audit"]) if quick else ("", "")
    away, let_go, said = taken_away(quick["away"], session_id) if quick else ("", "", "")
    if let_go:
        passed = "\n".join([passed, *let_go.splitlines()[1:]]) if passed else let_go
    took = "\n".join([ALONG, *(f"- {file}" for file in along)]) if along and not lacks else ""
    noted = "\n".join(x for x in (took, noted, no_audit, said) if x)
    secret = SECRET_RED if flagged and done is not None else ""
    held = failed or "\n".join(x for x in (secret, lacks, leaned, linted, packages, away) if x)
    if taken and not held and not dry:
        fd, path = tempfile.mkstemp(suffix=".gitmsg")
        with os.fdopen(fd, "w") as f:
            f.write(message(taken))
        r = git("commit", "-F", path)
        os.remove(path)
        held = f"Commit refused: {last_line(r)}" if r.returncode else ""
    elif taken and not held and git("diff", "--cached", "--quiet").returncode == 0:
        held = "Commit refused: nothing to commit"
    # Only what the ship staged goes back: a session's own staging stays.
    if held and (fresh := [path for state, path in taken if state[0] in " ?"]):
        git_on(fresh, "reset", "-q")
    return taken, flagged, noted, passed, held


def at_work(files: set, but: set = frozenset()) -> str:
    """Why a stop of several is refused, each of its FILES a working session, none of BUT, still writes, or ""."""
    # An idle neighbour's lines ride along, as in one session's stop.
    import registry
    whose = writing(files, "", {nn for nn in registry.entries() if idle(nn)} | but) if files else {}
    return "\n".join(["Nothing was saved.", *(
        SHARED.format(file=file, why=WRITES.format(nn=whose[file], way=way(whose[file])))
        for file in sorted(whose))]) if whose else ""


def moved_since(path: str, at: float) -> bool:
    """Whether the file at PATH changed after AT."""
    try:
        return os.path.getmtime(os.path.join(hook.ROOT, path)) > at
    except OSError:
        return False


def unrested(wrote: dict, recs: dict, more: bool) -> str:
    """What a dry reading says of each session it names still at work, each with the files it WROTE, or ""; MORE holds it too."""
    import registry
    live = registry.claude_records()
    busy = {nn: len(files) for nn, files in wrote.items() if files and registry.pid_of(recs[nn], live) and not idle(nn)}
    if not busy:
        return ""
    # A shell left running may still write: the save waits for it as for a turn.
    shell = {nn for nn in busy if live[recs[nn]["session_id"]].get("status") == "shell"}
    return "\n".join([*((f"Session {nn}'s turn ended, but its background shell still runs, and it wrote {n} of these files: "
                         "the save waits for that shell." if nn in shell else
                         f"Session {nn} still writes {n} of these files: it rests before the save.") for nn, n in busy.items()),
                      "Once they rest, this still holds it:" if more else "Nothing else holds it."])


def own(*numbers: str, dry: bool = False) -> tuple:
    """Saves what sessions NUMBERS wrote, and what whole() adds, for their stop: what it says, then whether a hold kept any of it.

    DRY, it runs the same checks as if each named session rested, saves nothing, and says all it met."""
    import registry
    import transcripts
    held_now = registry.entries()
    recs = {nn: held_now[nn] for nn in numbers if (held_now.get(nn) or {}).get("session_id")}
    here = git("rev-parse", "--abbrev-ref", "HEAD")
    if not recs or here.returncode:
        return "", False
    # Several sessions save as no one session: every red then holds, whoever wrote its file.
    several = len(numbers) > 1
    session_id = "" if several else recs[numbers[0]]["session_id"]
    if here.stdout.strip() != BRANCH:
        return f"On branch {here.stdout.strip()}, not {BRANCH}. Nothing was committed.", False
    if several:
        # Read before the lock: many transcripts take a minute, and no working session's save waits on them.
        # Unlocked, it never takes git's own lock: a save going on needs it.
        began, before = time.time(), {path: state for state, path in changed("--no-optional-locks")}
        wrote = {nn: transcripts.unsaved(set(before), nn, rec) for nn, rec in recs.items()}
        if not dry and (said := at_work(set().union(*wrote.values()))):
            return said, True
    with turn(), apart() if dry else contextlib.nullcontext():
        found = changed()
        paths = {path for _, path in found}
        if several:
            # What moved while it read or waited is read again.
            fresh = {path for state, path in found if before.get(path) != state or moved_since(path, began)}
            wrote = {nn: wrote[nn] & paths | (transcripts.unsaved(fresh, nn, rec) if fresh else set())
                     for nn, rec in recs.items()}
            mine = set().union(*wrote.values())
            if not dry and (said := at_work(mine & fresh)):
                return said, True
        else:
            mine = transcripts.unsaved(paths, numbers[0], recs[numbers[0]]) if found else set()
        stray = strays(found) & mine
        done = {nn for nn in recs if dry or idle(nn)} if several else None
        taken = stage(found, paths - mine | stray)
        taken, flagged, noted, passed, held = save(taken, session_id, done=done, dry=dry)
        # A file another session added by name waits staged, as it left it.
        if added := [path for state, path in found if state[0] == "A" and path not in mine]:
            git_on(added, "add", "-A")
    out = [left(flagged, stray if held else stray - {path for _, path in taken}, {}), noted]
    if dry and several:
        others_hold = at_work(mine, set(recs)).partition("\n")[2]
        held = "\n".join(x for x in (others_hold, held) if x)
        if rests := unrested(wrote, recs, bool(held)):
            return "\n".join(x for x in ("Nothing was saved.", rests, held, *out) if x), True
    if held:
        return "\n".join(x for x in ("Nothing was saved.", held, *out) if x), True
    if taken and dry:
        out = [f"{count(len(taken), 'path')} would be committed to {BRANCH}.", passed, *out]
    elif taken:
        publish_alone()
        out = [f"{count(len(taken), 'path')} successfully committed to {BRANCH}.",
               *(landed(taken, rec["session_id"], "") for rec in recs.values()), passed, *out]
    return "\n".join(x for x in out if x), bool(flagged)


def main() -> None:
    args = hook.words(TRIGGER)
    word = args.first()
    now = [w.lower() for w in args] == ["push", "now"]
    # Another session's number: its left-out files ride this save, while it sits idle.
    taking = word if re.fullmatch(r"\d{2}", word) and len(args) == 1 else ""
    if not taking and (word not in ("", "push") or len(args) > 1 and not now):
        hook.done("Say `/8-ship`, `/8-ship push`, `/8-ship push now` or `/8-ship NN`. Nothing else.")
    if taking and not idle(taking):
        hook.done(f"Nothing was saved. {WORKING.format(nn=taking)}")
    if now and hook.answering == "PreToolUse" and not asked_now(args.event.get("transcript_path") or ""):
        hook.done("Nothing was saved or pushed. \"Push now\" is my word alone, and my last messages never say it.")
    # A session's own push, never asked: it saves, and brings me the push.
    unasked = ""
    if word == "push" and not now and hook.answering == "PreToolUse" and not may_push(args.event):
        word, unasked = "", UNASKED

    here = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if here != BRANCH:
        hook.done(f"On branch {here}, not {BRANCH}. Nothing was committed.")

    copied = agenda_copy()
    session_id, began = args.event.get("session_id", ""), time.time()
    with turn():
        found = changed()
        stray = strays(found)
        whose = {path: nn for path, nn in (others({path for _, path in found} - stray, session_id) if found else {})
                 .items() if nn != taking}
        taken = stage(found, stray | set(whose))

        # A clean tree still has commits to push. Committing is what is optional
        # here, not pushing, so nothing returns early on an empty status.
        waiting = git("log", "--oneline", "@{u}..HEAD")
        pushing = (word == "push" and waiting.returncode == 0 and bool(taken or waiting.stdout.strip())
                   and not project.to_layer(hook.ROOT))
        if pushing:
            kept("starts", session_id)
        taken, flagged, noted, passed, held = save(taken, session_id, "@{u}" if pushing else "HEAD")
    went = set() if held else {path for _, path in taken}
    out = "\n".join(x for x in (left(flagged, stray - went, {path: nn for path, nn in whose.items() if path not in went}),
                                noted) if x)
    if held:
        if pushing:
            kept("refused", session_id, began, reason(held))
        hook.done(f"Nothing was saved{' or pushed' if word == 'push' else ''}.\n{held}"
                  + (f"\n{out}" if out else ""))
    after = ""
    if taken:
        publish_alone()
        after = "\n".join(x for x in (landed(taken, session_id, taking), needs_me()) if x)

    if word != "push":
        if not taken:
            hook.done("Nothing to ship." + "".join(f"\n{said}" for said in (copied, out, unasked) if said))
        layer = since_export()
        hook.done(f"{count(len(taken), 'path')} successfully committed to {BRANCH}."
                  + "".join(f"\n{said}" for said in (copied, layer, after, passed, out, unasked) if said))

    ahead = [x for x in git("log", "--oneline", "@{u}..HEAD").stdout.splitlines() if x]
    if not ahead:
        if pushing:
            kept("refused", session_id, began, "nothing left to push")
        hook.done("Nothing to push." + (f"\n{out}" if out else ""))
    # Only green leaves this Mac: another session's red lint saves, and holds the push.
    if passed:
        kept("refused", session_id, began, "lint red on other sessions' files")
        hook.done(f"Saved, not pushed: {count(len(ahead), 'commit')} kept on {BRANCH}.\n"
                  + passed.replace(PASSED, HELD_RED, 1) + "".join(f"\n{x}" for x in (copied, out) if x))

    if project.to_layer(hook.ROOT):
        hook.done(f"The push was refused: {BRANCH} pushes to the layer's public repository. "
                  f"Point it at this project's own: git branch --set-upstream-to origin/{BRANCH}.")
    if held := scan("@{u}"):
        kept("refused", session_id, began, reason(held))
        hook.done(f"Nothing was pushed: {count(len(ahead), 'commit')} kept on {BRANCH}.\n{held}"
                  + (f"\n{out}" if out else ""))
    code = changes_code("@{u}")  # read before the push moves @{u}
    held, priced = hold(code, session_id, now)
    if held:
        kept("refused", session_id, began, held.splitlines()[0][:120])
        hook.done(f"Saved, not pushed: {count(len(ahead), 'commit')} kept on {BRANCH}.\n{held}"
                  + "".join(f"\n{x}" for x in (copied, priced, out) if x))
    if going():
        kept("refused", session_id, began, "this Mac still proves the last push")
        hook.done(f"Saved, not pushed: {count(len(ahead), 'commit')} kept on {BRANCH}.\n{PROVING_LAST}"
                  + "".join(f"\n{x}" for x in (copied, out) if x))
    nn = seat(session_id) or "--"
    if not now and tries().get(nn, 0) >= MOST:
        kept("refused", session_id, began, f"{MOST} reds on this Mac")
        hook.done(f"Saved, not pushed: {count(len(ahead), 'commit')} kept on {BRANCH}.\n{SPENT}"
                  + "".join(f"\n{x}" for x in (copied, out) if x))
    sha = git("rev-parse", "HEAD").stdout.strip()
    if not now and (waits := unboxed(nn, sha)):
        kept("refused", session_id, began, "GitHub's red files not yet green in a box")
        hook.done(f"Saved, not pushed: {count(len(ahead), 'commit')} kept on {BRANCH}.\n{waits}"
                  + "".join(f"\n{x}" for x in (copied, out) if x))
    push_run(sha, session_id, code, began)
    hook.done(f"{count(len(ahead), 'commit')} saved. " + (PROVES if code else SENDS).format(sha=sha[:8])
              + "".join(f"\n{x}" for x in (priced, copied, passed, out) if x))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=(
        "With no verb, the hook behind /8-ship. /8-ship saves: it commits what should ship. "
        "/8-ship push saves, then pushes unless the push should wait. /8-ship push now pushes on my word. "
        "/8-ship NN saves idle session NN's files too."))
    ap.add_argument("verb", nargs="?", choices=["deployed", "recount", "own", "publish"],
                    help="deployed <commit> <folder>: prints the deploy's one line. recount: recounts each road. "
                         "publish <commit>: runs the commit's publishes, for a save that never waits. "
                         "own NN …: saves what the named sessions wrote, in one commit, for their stop; "
                         f"exits {HELD} when a hold kept any of it.")
    ap.add_argument("commit", nargs="?")
    ap.add_argument("folder", nargs="*")
    ap.add_argument("--dry", action="store_true", help="after own NN …: runs its checks alone, and saves nothing.")
    args = ap.parse_args()
    if args.verb == "deployed" and args.folder:
        print(deployed(git("rev-parse", args.commit).stdout.strip() or args.commit, args.folder[0]))
        count_roads()
    elif args.verb == "recount":
        import roads
        roads.recount()
    elif args.verb == "publish" and args.commit:
        tell(publish(args.commit), args.commit)
        count_roads()
    elif args.verb == "own" and args.commit:
        told, stays = own(args.commit, *args.folder, dry=args.dry)
        print(told)
        sys.exit(HELD if stays else 0)
    else:
        main()
