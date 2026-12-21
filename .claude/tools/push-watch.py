#!/usr/bin/env python3
"""push-watch.py — GitHub's checks on one push, watched to their end, and told to the session each verdict is for."""

import contextlib
import datetime
import fcntl
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
import traceback

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import panes  # noqa: E402
import roads  # noqa: E402
import transcripts  # noqa: E402
from commands import last_line  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORKFLOWS = os.path.join(ROOT, ".github", "workflows")
LOG = os.path.join(ROOT, ".claude", "state", "push-watch", "log")
# A watch's lock, its push's first 8 characters before it, and where a failed one says why.
LOCK, ERRORS = ".lock", os.path.join(os.path.dirname(LOG), "errors")
# Each push, as hooks/8-ship.py keeps it, and the proof's log one changing code starts.
SHIPS = os.path.join(ROOT, ".claude", "state", "8-ship", "ships")
PROOFS = os.path.join(ROOT, ".claude", "state", "proof", "pushes")
SHIP = re.compile(r"^(\S+ \S+) · pushed (\S+) · .*?session (\S+) ")
# Seconds a push has to start its watch, and seconds mend() looks back for one gone.
SETTLE, BACK = 60, 2 * 3600
# Where the staging says whether it is open.
TARGETS = os.path.join("code", "checks", "targets.ts")
USAGE = """\
    push-watch.py <commit> <NN> <pane> <code|no-code>
    push-watch.py wait <commit>     wait for that push's verdict, and print its line
    push-watch.py night             read the newest night run, keep it, and print its line

hooks/8-ship.py starts it the moment a push lands: the push returns within a
minute, and this waits for GitHub instead, WAIT seconds at most, the longest
job limit the workflows name. A project with no .github/workflows/ waits for
nothing. 1100's Tests tab shows the push under session NN while this runs.

While the run goes, each job ending red is typed into the pushing session's
pane at once, as one line: the job, its failed step, its link, then HEARD.
A job failing twice is typed once; one with no failed step is no red.

Its verdict reaches the session that pushed, as my push watcher's report:
  a red names each failed step, its job and first error line, then the rule
      that says what follows a failure, then where each red goes. A red whose
      log names files other sessions wrote is typed into each writer's pane
      instead, with its own files alone; the pushing session hears who was
      told, and the red too when no writer can hear it;
  a green on a push changing code, while the staging's target in
      code/checks/targets.ts reads not open, says to deploy it now, by the
      skill deploy. The watch itself never deploys;
  checks still unread, or still running, once WAIT ends are typed too.
Each verdict is also kept as one line in LOG, typed or not.

A watch holds its push's lock, LOCK, while it runs; the kernel frees it
however it ends. Nobody holding it and no line kept → it is gone. `wait` then
reads GitHub itself, and types and keeps the verdict in its place. So does
1100, in mend(), for every push of the last hours. A watch that fails says
why in ERRORS.

The night run, nightly.yml's whole run of every lane, is read by `night`, and
by mend() every NIGHT_EVERY seconds once 03:00 passed, until that day's word
is kept in lib/roads.py's night.json. A red names its first failed test, is
typed once into each session that wrote a file it names, and pauses every
deploy until a push's green changes a file it names."""


def longest_limit() -> int:
    """The longest timeout-minutes any workflow names, in seconds, else checks.yml's 20 minutes."""
    limits = [int(m) * 60 for name in (os.listdir(WORKFLOWS) if os.path.isdir(WORKFLOWS) else [])
              if name.endswith((".yml", ".yaml"))
              for m in re.findall(r"^\s*timeout-minutes:\s*(\d+)\s*$",
                                  open(os.path.join(WORKFLOWS, name)).read(), re.M)]
    return max(limits, default=1200)


WAIT, EVERY = longest_limit(), 10  # seconds: the longest wait for the checks, and each look
# The last lines of a failure report: the rule that says what follows it,
# then where each red goes, the moment it is read.
WEIGH = ('Each is weighed before it is fixed: .claude/moments/thinking.md, '
         'under "Finish what was asked".')
ROUTE = ("Each red goes back now, to the flow whose test failed: the almanac "
         "flow or mission naming its file. Tell me in this turn: the flow, "
         "the test, its error line. Its session still runs → a hand-off, "
         '"Send to session NN.", above its copy. It stopped → ready a new '
         "session's row on your launch page, as launch Step 4 writes one, "
         "from its mission, the red named. No flow claims it → tell me plainly.")
# A line naming why a step failed: a thrown error, a leak, an audit's count.
CAUSE = re.compile(r"^\s*Error\b|leaks found|vulnerabilities found|error TS\d+|ERR_")
TIMESTAMP = re.compile(r"^\S+Z ")
COLOUR = re.compile(r"\x1b\[[0-9;]*m")
# A file's path as a log names it: one folder at least, then its name.
PATH = re.compile(r"[\w@.$\[\]-]+(?:/[\w@.$\[\]-]+)+\.\w+")
# What a session hears after reds in files it wrote, on any push: my one
# push word covers its fix, as hooks/8-ship.py's TRIES counts it.
THEIRS = "Nothing deploys while GitHub reads red."
FIX = ("Fix it at its cause, and never loosen a test to pass. Name each fix in your turn. "
       "Then type /8-ship push: my push word covers it, {left}.")
PASSED = "GitHub's checks successfully passed."
# What follows a red job typed as it ends: the push still waits for the whole run.
HEARD = ("Start its fix now. Push once, with every fix, once the run has ended. "
         "A failed step skips its job's later steps: run that job's test files on this Mac "
         "before you push. For a backend slice, run only the test files you changed, "
         "and those reading the code you changed.")
# The line after PASSED, for a push changing code, while the staging is not open.
DEPLOY = ("The first launch is not open, so GitHub's green deploys: "
          "deploy it now, by the skill deploy.")
# A commit's runs, read from the commit itself. GitHub's list of runs by
# commit may never name one: it once missed a push's.
QUERY = ("query($owner:String!,$name:String!,$sha:GitObjectID!){repository(owner:$owner,name:$name){"
         "object(oid:$sha){... on Commit{checkSuites(first:100){nodes{status conclusion "
         "workflowRun{databaseId url event}}}}}}}")


def gh(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], cwd=ROOT, capture_output=True, text=True)


def causes(log: str) -> list:
    """Each failed step's first line naming its error, in the run's order."""
    # The log names no step, so each "##[error]" line, which closes a failed step, cuts it.
    found, block = [], []
    for raw in log.splitlines():
        text = COLOUR.sub("", TIMESTAMP.sub("", raw.split("\t", 2)[-1])).strip()
        if text.startswith("##[error]"):
            named = [x for x in block if CAUSE.search(x)]
            found.append(named[0] if named else (block[-1] if block else text))
            block = []
        elif text:
            block.append(text)
    return found


def tracked() -> list:
    """Every file git tracks in the project."""
    return subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                          text=True).stdout.splitlines()


def files_named(log: str, names: dict) -> set:
    """The project's files a log names."""
    # A log names a file from its package's folder, or GitHub's machine's root, so a path counts
    # when exactly one file of that name ends it, or ends with it.
    found = set()
    for token in set(PATH.findall(log)):
        token = token.removeprefix("./")
        hits = [p for p in names.get(os.path.basename(token), [])
                if p == token or p.endswith("/" + token) or token.endswith("/" + p)]
        if len(hits) == 1:
            found.add(hits[0])
    return found


def push_run(answer: str) -> dict:
    """The newest run a push started, in QUERY's answer, or {} for none yet."""
    # Another app's suite holds no run.
    commit = json.loads(answer)["data"]["repository"]["object"] or {"checkSuites": {"nodes": []}}
    found = [{**s["workflowRun"], "status": s["status"], "conclusion": s["conclusion"]}
             for s in commit["checkSuites"]["nodes"] if (s["workflowRun"] or {}).get("event") == "push"]
    return max(found, key=lambda run: run["databaseId"], default={})


def red_jobs(run: dict, heard: set) -> list:
    """Each job of a running run that ended red since the last look, as its line."""
    # `heard` keeps the names already told, so a job failing twice is told once.
    got = json.loads(gh("run", "view", str(run["databaseId"]), "--json", "jobs").stdout or "{}")
    out = []
    for j in got.get("jobs", []):
        failed = [s["name"] for s in j.get("steps") or [] if s.get("conclusion") == "failure"]
        if j.get("conclusion") == "failure" and failed and j["name"] not in heard:
            heard.add(j["name"])
            out.append(f"{j['name']}, {' and '.join(failed)}: {j.get('url') or run['url']}")
    return out


def checks(sha: str, hear=None) -> tuple:
    """What GitHub's checks said of `sha`, or why unread, each red and its files, then the files to pass again."""
    # `hear` takes the first red as it ends. The last answer holds a red's line to its failed tests' files alone,
    # when its log names them, and "" to the first red's, which no line of the reds names.
    end, heard, sent = time.monotonic() + WAIT, set(), ""
    while True:
        try:
            r = gh("api", "graphql", "-F", "owner={owner}", "-F", "name={repo}", "-F", f"sha={sha}",
                   "-f", f"query={QUERY}")
        except FileNotFoundError:
            return "GitHub's checks were not read: gh is not installed.", [], {}
        if r.returncode != 0:
            # One lost connection is no verdict: read again until WAIT ends.
            if time.monotonic() + EVERY > end:
                return f"GitHub's checks were not read: {last_line(r)}", [], {}
            time.sleep(EVERY)
            continue
        try:
            run = push_run(r.stdout)
        except (ValueError, KeyError, TypeError):
            # An answer of no known shape is no verdict either.
            if time.monotonic() + EVERY > end:
                return "GitHub's checks were not read: its answer has no known shape.", [], {}
            time.sleep(EVERY)
            continue
        if run.get("status") == "COMPLETED":
            break
        if run and hear:
            try:
                before = set(heard)
                if lines := red_jobs(run, heard):
                    # Only the first red is typed at once: the run's verdict names every other red.
                    sent = max((n for n in heard - before if lines[0].startswith(f"{n}, ")), key=len, default="")
                    hear(lines[0])
                    hear = None
            except (ValueError, KeyError, TypeError):
                pass  # a look of no known shape: the next one reads again
        if time.monotonic() + EVERY > end:
            if not run:
                return f"GitHub started no check on it within {WAIT // 60} minutes.", [], {}
            return f"GitHub's checks still run after {WAIT // 60} minutes: {run['url']}", [], {}
        time.sleep(EVERY)
    if run["conclusion"] == "SUCCESS":
        return PASSED, [], {}
    # A run holds several jobs, side by side, and jobs share step names. Each
    # log line opens with its job's name, so each job's failed steps pair
    # with the causes, and the files, in its own lines alone.
    jobs = json.loads(gh("run", "view", str(run["databaseId"]), "--json", "jobs").stdout or "{}")
    log = gh("run", "view", str(run["databaseId"]), "--log-failed").stdout or ""
    names = {}
    for path in tracked():
        names.setdefault(os.path.basename(path), []).append(path)
    reds, again = [], {}
    for j in jobs.get("jobs", []):
        failed = [s["name"] for s in j["steps"] if s["conclusion"] == "failure"]
        if not failed:
            continue
        own = "\n".join(x for x in log.splitlines() if x.split("\t", 1)[0] == j["name"])
        lines, files, held = causes(own), files_named(own, names), failed_files(own, names)
        if j["name"] == sent:
            # The red typed at once is not told again. Its files wait all the same.
            again[""] = held or files
            continue
        told = [f"- {j['name']}, {step}: {lines[i]}" if i < len(lines) else f"- {j['name']}, {step}"
                for i, step in enumerate(failed)]
        reds += [(line, files) for line in told]
        if held:
            again |= dict.fromkeys(told, held)
    return f"GitHub's checks failed: {run['url']}", reds, again


# A failed node test, as a run's log names it, then the line naming where it sits.
# pnpm running several packages opens each line on its package's: "code/tokens test: ".
NOT_OK = re.compile(r"^(?:\S+ \S+: )?\s*not ok \d+ - (.+)$")
WHERE = re.compile(r"^(?:\S+ \S+: )?\s*location: '(.+?):\d+:\d+'$")
# A test file's own line, named by its path.
ITSELF = re.compile(r"^\S+\.ts$")
# Seconds between two reads of the night run by mend(), and the hour it starts.
NIGHT_EVERY, NIGHT_HOUR = 600, 3


def failures(log: str, names: dict) -> list:
    """Each failed test a log names, in order: its file, "" for none known, and its name."""
    out, name = [], None
    for raw in log.splitlines():
        text = COLOUR.sub("", TIMESTAMP.sub("", raw.split("\t", 2)[-1]))
        if found := NOT_OK.match(text):
            if name:
                out.append(("", name))
            name = found.group(1)
        elif name and (found := WHERE.match(text)):
            out.append((min(files_named(found.group(1), names), default=""), name))
            name = None
    return out + ([("", name)] if name else [])


def failed_tests(log: str, names: dict) -> list:
    """Each failed test a log names, "its file · its name", once, in order."""
    return list(dict.fromkeys(f"{file} · {name}" for file, name in failures(log, names)
                              if file and not ITSELF.match(name)))


def failed_files(log: str, names: dict) -> set:
    """The test files holding a log's failed tests, or none once one of them sits in no known test file."""
    found = {file for file, _ in failures(log, names)}
    return found if all(file.endswith(".test.ts") for file in found) else set()


def changed(old: str, new: str) -> list:
    """The files a commit changed since another, by git."""
    return subprocess.run(["git", "diff", "--name-only", old, new], cwd=ROOT, capture_output=True,
                          text=True).stdout.splitlines()


def night() -> str:
    """The newest finished night run's line, kept once, its red typed into each writer it names."""
    listed = json.loads(gh("run", "list", "--workflow", "nightly.yml", "--limit", "1", "--json",
                           "databaseId,createdAt,status,conclusion").stdout or "[]")
    if not listed or listed[0]["status"] != "completed":
        return roads.night_line()
    start = listed[0]
    if roads.night().get("run") == start["databaseId"]:
        return roads.night_line()
    # A line opening on the word: the log also prints the step's own script, which holds it.
    log = gh("run", "view", str(start["databaseId"]), "--log").stdout or ""
    if any(COLOUR.sub("", TIMESTAMP.sub("", raw.split("\t", 2)[-1])).startswith("Skipped:")
           for raw in log.splitlines()):
        word = {"state": "skipped"}
    else:
        whole = json.loads(gh("run", "list", "--workflow", "checks.yml", "--branch", "work", "--event",
                              "workflow_dispatch", "--limit", "1", "--json",
                              "databaseId,createdAt,status,conclusion,headSha,url").stdout or "[]")
        run = whole[0] if whole and whole[0]["createdAt"] >= start["createdAt"] else None
        if not run or run["status"] != "completed":
            return roads.night_line()
        word = {"state": "green", "commit": run["headSha"]}
        if run["conclusion"] != "success":
            names = {}
            for path in tracked():
                names.setdefault(os.path.basename(path), []).append(path)
            log = gh("run", "view", str(run["databaseId"]), "--log-failed").stdout or ""
            tests = failed_tests(log, names)
            word = {"state": "red", "commit": run["headSha"], "said": tests[0] if tests else run["url"],
                    "files": sorted({t.split(" · ")[0] for t in tests}), "url": run["url"]}
            reds = [(f"- {t}", {t.split(' · ')[0]}) for t in tests]
            for owner, got in sorted(night_owners(reds).items()):
                if pane := panes.pane_of(owner):
                    # One line: a newline in a pane presses Return.
                    panes.say(pane, " ".join([f"{transcripts.WATCH}the night run on {run['headSha'][:8]}: "
                                              f"red: {run['url']}", *got, WEIGH,
                                              "Deploys pause until a fix reads green."]))
    roads.keep_night({**word, "run": start["databaseId"]})
    return roads.night_line()


def night_owners(reds: list) -> dict:
    """Each session on record that wrote a red's file, to its red lines."""
    whose = transcripts.writers({file for _, files in reds for file in files}, "")
    out = {}
    for line, files in reds:
        for owner in {whose[f] for f in files if f in whose}:
            out.setdefault(owner, []).append(line)
    return out


def cleared(sha: str) -> None:
    """A red night run cleared by a push whose green changed a file it names."""
    was = roads.night()
    if was.get("state") == "red" and set(changed(was.get("commit", ""), sha)) & set(was.get("files", [])):
        roads.keep_night({**was, "state": "green", "said": f"fixed by {sha[:8]}"})


def staging_open() -> bool:
    """Whether the staging's target reads open, as targets.ts's isOpen says."""
    # Unreadable counts as open: a deploy then takes my word.
    if not os.path.isfile(os.path.join(ROOT, TARGETS)):
        return True
    try:
        r = subprocess.run(["node", "--input-type=module", "-e",
                            f"import {{ firstLaunch, isOpen }} from './{TARGETS}';"
                            " process.stdout.write(String(isOpen(firstLaunch)));"],
                           cwd=ROOT, capture_output=True, text=True)
    except FileNotFoundError:
        return True
    return r.stdout.strip() != "false"


def report(sha: str, code: bool, hear=None) -> tuple:
    """GitHub's verdict on `sha`, as the pushing session hears it, its reds, and the files to pass again."""
    said, reds, again = checks(sha, hear)
    if said == PASSED and code and not staging_open():
        said = f"{said}\n{DEPLOY}"
    return said, reds, again


def sessions(numbers: list) -> str:
    """The sessions, named in words: one, or a list joined by "and"."""
    return ("Session " if len(numbers) == 1 else "Sessions ") + " and ".join(numbers)


def ship():
    """hooks/8-ship.py, loaded: its TRIES, counted by each red and cleared by a green."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("ship", os.path.join(here, "hooks", "8-ship.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fix(nn: str, s) -> str:
    """What follows a red for session NN, its try counted: my push word covers its fix."""
    n = s.counted(nn, True)
    return FIX.format(left="this was its last try" if n >= s.MOST else f"try {n + 1} of {s.MOST}")


def tell(sha: str, nn: str, said: str, reds: list, again: dict) -> tuple:
    """Types each red into each other writer holding a pane; returns what the pusher hears, and who was told."""
    # A push carries every session's files: each red goes to whoever wrote it, and one nobody running wrote, to me.
    s = ship()
    # A log also names the scripts its job ran: a file no session wrote says nothing.
    theirs, own, nobody = transcripts.owned(reds, nn)
    mine = [line for line, _ in reds if line in own]
    unowned = [line for line, _ in reds if line in nobody]
    told = []
    for owner, got in sorted(theirs.items()):
        named = ", ".join(sorted({file for _, files in got for file in files}))
        pane = panes.pane_of(owner)
        # One line: a newline in a pane presses Return.
        if pane and panes.say(pane, " ".join([
                f"{transcripts.WATCH}{sha[:8]}, session {nn}'s push: {said}",
                *(line for line, _ in got), f"Each is in a file you wrote: {named}.", THEIRS, fix(owner, s)])):
            told.append(owner)
        else:
            mine += [line for line, _ in got if line not in mine]
    # Whoever fixes a red proves its test files in a box before its next push: hooks/8-ship.py's REDS.
    kept = set()
    for line, files in reds:
        failed = again.get(line, files)
        wrote = {owner: {f for named, fs in theirs[owner] if named == line for f in fs} for owner in told}
        if line in mine or line in unowned:
            kept |= set(failed)
        # A failed file none of those told wrote is proven by each of them: the red is theirs to fix.
        left = set(again.get(line, ())) - set().union(*wrote.values()) if line not in mine else set()
        for owner, its in wrote.items():
            if its and (due := its & set(failed) | left):
                s.red_files(owner, sorted(due))
    if kept:
        s.red_files(nn, sorted(kept))
    lines = [said]
    if mine:
        lines += [*mine, WEIGH, fix(nn, s)]
    if unowned:
        lines += [*unowned, ROUTE]
    if told:
        were = "was" if len(told) == 1 else "were"
        whose = "the other reds' files" if mine or unowned else "every red's file"
        lines.append(f"{sessions(told)} wrote {whose}, and {were} told. Nothing deploys while GitHub reads red.")
    return "\n".join(lines), told


def keep(sha: str, nn: str, said: str, typed: bool, told: list) -> None:
    """One line in LOG: when, the commit, the session, the verdict, and each session told."""
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    first = said.splitlines()[0] + (f" · told {' '.join(told)}" if told else "")
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG, "a") as f:
        f.write(f"{stamp} · {sha[:8]} · session {nn or '--'} · {'typed' if typed else 'not typed'} · {first}\n")


@contextlib.contextmanager
def lock(sha: str):
    """The lock of one push's watch, taken: True, or False while another holds it."""
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(os.path.join(os.path.dirname(LOG), sha[:8] + LOCK), "a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield False
            return
        yield True


def verdict(sha: str) -> str:
    """The line LOG keeps for a push, or "" for none yet."""
    try:
        with open(LOG) as f:
            return next((x.rstrip("\n") for x in f if f" · {sha[:8]} · " in x), "")
    except OSError:
        return ""


def gone(sha: str) -> bool:
    """Whether no watch runs for a push, and no line of it is kept."""
    if verdict(sha):
        return False
    with lock(sha) as free:
        return free and not verdict(sha)


def pushes() -> list:
    """Each push SHIPS keeps from the last BACK seconds: commit, session, age in seconds."""
    out, now = [], time.time()
    try:
        with open(SHIPS) as f:
            lines = f.readlines()
    except OSError:
        return []
    for line in lines:
        if m := SHIP.match(line):
            age = now - time.mktime(time.strptime(m[1], "%Y-%m-%d %H:%M:%S"))
            if age <= BACK:
                out.append((m[2], m[3], age))
    return out


def run_watch(sha: str, nn: str, pane: str, code: bool, again: bool = False) -> bool:
    """One push watched to its verdict, typed and kept; False when another watch holds it, or it is kept."""
    with lock(sha) as mine:
        if not mine or (verdict(sha) and not again):
            return False
        try:
            def hear(job: str) -> None:
                # One line: a newline in a pane presses Return.
                panes.say(pane, f"{transcripts.WATCH}{sha[:8]}, your push: a job failed as it ended: {job} {HEARD}")

            said, reds, failed = report(sha, code, hear)
            told = []
            if failed.get(""):
                # The first red was typed into the pushing session alone, to fix: its files wait for its box.
                ship().red_files(nn or "--", sorted(failed[""]))
            if said.startswith(PASSED):
                cleared(sha)
                # GitHub's green ends the fixes my one push word covered.
                ship().counted(nn or "--", False)
            elif reds:
                said, told = tell(sha, nn, said, reds, failed)
            elif said.startswith("GitHub's checks failed"):
                said = f"{said}\n{fix(nn or '--', ship())}"
            # One line: a newline in a pane presses Return.
            typed = panes.say(pane, f"{transcripts.WATCH}{sha[:8]}, your push: " + " ".join(said.splitlines()))
            keep(sha, nn, said, typed, told)
        except Exception:
            with open(ERRORS, "a") as f:
                f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {sha[:8]}\n{traceback.format_exc()}")
            raise
    return True


def start(sha: str, nn: str) -> tuple:
    """The words a push's own watch was started with, read again from its session and its proof."""
    return panes.pane_of(nn) or "", os.path.isfile(os.path.join(PROOFS, sha[:8] + ".log"))


def wait(sha: str) -> str:
    """The line a push's verdict is kept as, waited for; the watch gone, read from GitHub itself."""
    seen = 0
    while not (line := verdict(sha)):
        seen = seen + 1 if gone(sha) else 0
        if seen >= 2:
            nn = next((n for s, n, _ in pushes() if s[:8] == sha[:8]), "--")
            pane, code = start(sha, nn)
            run_watch(sha, nn, pane, code)
            seen = 0
        else:
            time.sleep(EVERY)
    return line


def mend(every: int = 60) -> None:
    """1100's timer: each recent push whose watch is gone is watched again, and the night run read."""
    # A session idle on the watcher's typed line then hears it without asking.
    read_at = 0.0
    while True:
        try:
            today = time.strftime("%Y-%m-%d")
            if (time.localtime().tm_hour >= NIGHT_HOUR and not roads.night().get("at", "").startswith(today)
                    and time.time() - read_at >= NIGHT_EVERY):
                read_at = time.time()
                night()
            for sha, nn, age in pushes():
                if age > SETTLE and gone(sha):
                    pane, code = start(sha, nn)
                    subprocess.Popen([sys.executable, os.path.abspath(__file__), full(sha), nn, pane,
                                      "code" if code else "no-code"], cwd=ROOT, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except Exception:
            traceback.print_exc()
        time.sleep(every)


def full(sha: str) -> str:
    """A commit's whole name, as GitHub takes it."""
    r = subprocess.run(["git", "rev-parse", sha], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() or sha


def main(argv: list) -> int:
    if argv[:1] in (["-h"], ["--help"]):
        import argparse
        argparse.ArgumentParser(prog="push-watch.py", description=__doc__, epilog=USAGE,
                                formatter_class=argparse.RawDescriptionHelpFormatter).parse_args(argv)
    if argv == ["night"]:
        print(night())
        return 0
    if len(argv) == 2 and argv[0] == "wait":
        print(wait(full(argv[1])))
        return 0
    if len(argv) != 4 or argv[3] not in ("code", "no-code"):
        print("push-watch.py takes four words: <commit> <NN> <pane> <code|no-code>, or wait <commit>.",
              file=sys.stderr)
        return 2
    sha, nn, pane, code = argv
    if not os.path.isdir(WORKFLOWS):
        return 0
    run_watch(sha, nn, pane, code == "code", again=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
