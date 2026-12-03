#!/usr/bin/env python3
"""push-watch.py — GitHub's checks on one push, watched to their end, and told to the session each verdict is for.

    push-watch.py <commit> <NN> <pane> <code|no-code>
    push-watch.py wait <commit>     wait for that push's verdict, and print its line

hooks/8-ship.py starts it, on its own, the moment a push lands: the push
returns within a minute, and this waits for GitHub instead. It waits WAIT
seconds at most, the longest job limit the workflows name, so a job past
it has already failed. A project with no .github/workflows/ waits for
nothing.

1100's Tests tab shows the push under session NN while this runs: it
reads this process's own words, tools/tests-page.py's watches().

Its verdict reaches the session that pushed, typed into its pane, as my
push watcher's report:
  a red names each step that failed, with its job and its first error
      line, then the rule that says what follows a failure, then where
      each red goes. Unread, a failed check went unseen for weeks.
      A red whose job's log names files other sessions on record wrote is
      typed into each writer's pane instead, with its own files alone: a
      push carries every session's files, and the pushing session once
      handed me each such red to carry. The pushing session then hears
      who was told. No written file named, a file the pushing session
      wrote itself, or a writer with no pane → the pushing session hears
      the red too;
  a green on a push changing code, while the staging's target in
      code/checks/targets.ts reads not open, says to deploy it now, by the
      skill deploy: before the first launch opens, GitHub's green deploys. The
      watch itself never deploys. An open staging adds no such line;
  any other green types nothing: the tab shows it;
  checks still unread, or still running, once WAIT ends are typed too.
Each verdict is also kept as one line in LOG, typed or not.

A watch can be gone: on 3 December e1f2a3b4's ended with no line, and four
sessions waited three minutes on a signal nobody was going to send. So a
watch holds its push's lock, LOCK, for as long as it runs, and the kernel
frees it however it ends. Nobody holding it and no line kept → it is gone.
`wait` then reads GitHub itself, and types and keeps the verdict in its
place. So does 1100, in mend(), for every push of the last hours: a session
idle on the watcher's typed line hears it without asking. A watch that
fails says why in ERRORS, and its push reads gone.
"""

import contextlib
import datetime
import fcntl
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
import transcripts  # noqa: E402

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


def longest_limit() -> int:
    """The longest timeout-minutes any workflow names, in seconds, or
    checks.yml's 20 minutes when none names one."""
    limits = [int(m) * 60 for name in (os.listdir(WORKFLOWS) if os.path.isdir(WORKFLOWS) else [])
              if name.endswith((".yml", ".yaml"))
              for m in re.findall(r"^\s*timeout-minutes:\s*(\d+)\s*$",
                                  open(os.path.join(WORKFLOWS, name)).read(), re.M)]
    return max(limits, default=1200)


WAIT, EVERY = longest_limit(), 10  # seconds: the longest wait for the checks, and each look
# The last lines of a failure report: the rule that says what follows it,
# then where each red goes, the moment it is read.
WEIGH = ('Each is weighed before it is fixed: .claude/rules/thinking.md, '
         'under "Finish what was asked".')
ROUTE = ("Each red goes back now, to the flow whose test failed: the agenda "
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
# What a session hears after reds in files it wrote, on another's push.
THEIRS = "Fix each before your next push: nothing deploys while GitHub reads red."
PASSED = "GitHub's checks successfully passed."
# The line after PASSED, for a push changing code, while the staging is not open.
DEPLOY = ("The first launch is not open, so GitHub's green deploys: "
          "deploy it now, by the skill deploy.")
# A commit's runs, read from the commit itself. GitHub's list of runs by
# commit may never name one: on 2 December it missed a1b2c3d4's.
QUERY = ("query($owner:String!,$name:String!,$sha:GitObjectID!){repository(owner:$owner,name:$name){"
         "object(oid:$sha){... on Commit{checkSuites(first:100){nodes{status conclusion "
         "workflowRun{databaseId url event}}}}}}}")


def gh(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], cwd=ROOT, capture_output=True, text=True)


def last_line(r: subprocess.CompletedProcess) -> str:
    text = (r.stderr or r.stdout).strip().splitlines()
    return text[-1] if text else "no reason given"


def causes(log: str) -> list:
    """Each failed step's first line naming its error, in the run's order.

    The log names no step, so each "##[error]" line, which closes a failed
    step, cuts it: the cause is the first CAUSE line since the cut before.
    No such line → the last line before the cut."""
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
    """The project's files a log names. A log names a file from its own
    package's folder, or from GitHub's machine's root, so a path counts
    when exactly one file of that name ends it, or ends with it."""
    found = set()
    for token in set(PATH.findall(log)):
        token = token.removeprefix("./")
        hits = [p for p in names.get(os.path.basename(token), [])
                if p == token or p.endswith("/" + token) or token.endswith("/" + p)]
        if len(hits) == 1:
            found.add(hits[0])
    return found


def push_run(answer: str) -> dict:
    """The newest run a push started, in QUERY's answer, or {} for none yet:
    GitHub's word, its conclusion, its number and its address. Another
    app's suite holds no run."""
    commit = json.loads(answer)["data"]["repository"]["object"] or {"checkSuites": {"nodes": []}}
    found = [{**s["workflowRun"], "status": s["status"], "conclusion": s["conclusion"]}
             for s in commit["checkSuites"]["nodes"] if (s["workflowRun"] or {}).get("event") == "push"]
    return max(found, key=lambda run: run["databaseId"], default={})


def checks(sha: str) -> tuple:
    """What GitHub's checks said of `sha`, or why they were not read, then
    each red: its line, and the project's files its job's log names."""
    end = time.monotonic() + WAIT
    while True:
        try:
            r = gh("api", "graphql", "-F", "owner={owner}", "-F", "name={repo}", "-F", f"sha={sha}",
                   "-f", f"query={QUERY}")
        except FileNotFoundError:
            return "GitHub's checks were not read: gh is not installed.", []
        if r.returncode != 0:
            # One lost connection is no verdict: read again until WAIT ends.
            if time.monotonic() + EVERY > end:
                return f"GitHub's checks were not read: {last_line(r)}", []
            time.sleep(EVERY)
            continue
        try:
            run = push_run(r.stdout)
        except (ValueError, KeyError, TypeError):
            # An answer of no known shape is no verdict either.
            if time.monotonic() + EVERY > end:
                return "GitHub's checks were not read: its answer has no known shape.", []
            time.sleep(EVERY)
            continue
        if run.get("status") == "COMPLETED":
            break
        if time.monotonic() + EVERY > end:
            if not run:
                return f"GitHub started no check on it within {WAIT // 60} minutes.", []
            return f"GitHub's checks still run after {WAIT // 60} minutes: {run['url']}", []
        time.sleep(EVERY)
    if run["conclusion"] == "SUCCESS":
        return PASSED, []
    # A run holds several jobs, side by side, and jobs share step names. Each
    # log line opens with its job's name, so each job's failed steps pair
    # with the causes, and the files, in its own lines alone.
    jobs = json.loads(gh("run", "view", str(run["databaseId"]), "--json", "jobs").stdout or "{}")
    log = gh("run", "view", str(run["databaseId"]), "--log-failed").stdout or ""
    names = {}
    for path in tracked():
        names.setdefault(os.path.basename(path), []).append(path)
    reds = []
    for j in jobs.get("jobs", []):
        failed = [s["name"] for s in j["steps"] if s["conclusion"] == "failure"]
        if not failed:
            continue
        own = "\n".join(x for x in log.splitlines() if x.split("\t", 1)[0] == j["name"])
        lines, files = causes(own), files_named(own, names)
        reds += [(f"- {j['name']}, {step}: {lines[i]}" if i < len(lines)
                  else f"- {j['name']}, {step}", files) for i, step in enumerate(failed)]
    return f"GitHub's checks failed: {run['url']}", reds


def staging_open() -> bool:
    """Whether the staging's target reads open, as targets.ts's isOpen
    says. A project without it, or a target that cannot be read, counts as
    open: a deploy then takes my word."""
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


def report(sha: str, code: bool) -> tuple:
    """GitHub's verdict on `sha`, as the pushing session hears it, its reds,
    and whether it is typed: a plain green is not."""
    said, reds = checks(sha)
    if said != PASSED:
        return said, reds, True
    if code and not staging_open():
        return f"{said}\n{DEPLOY}", reds, True
    return said, reds, False


def sessions(numbers: list) -> str:
    """"Session 21", or "Sessions 21 and 22"."""
    return ("Session " if len(numbers) == 1 else "Sessions ") + " and ".join(numbers)


def tell(sha: str, nn: str, said: str, reds: list) -> tuple:
    """Types each red into every other session on record that wrote a file
    of it and holds a pane, with its own files alone. Returns what is left
    for the pushing session to hear, and the sessions told: a red no
    running session wrote a file of, one it wrote a file of itself, and one
    a writer could not hear."""
    whose = transcripts.writers({file for _, files in reds for file in files}, nn)
    theirs, mine = {}, []
    for line, files in reds:
        # A log also names the scripts its job ran: a file no session wrote says nothing.
        owners = {whose[file] for file in files if file in whose}
        for owner in owners - {nn}:
            theirs.setdefault(owner, []).append((line, {file for file in files if whose.get(file) == owner}))
        if nn in owners or not owners:
            mine.append(line)
    told = []
    for owner, got in sorted(theirs.items()):
        named = ", ".join(sorted({file for _, files in got for file in files}))
        pane = panes.pane_of(owner)
        # One line: a newline in a pane presses Return.
        if pane and panes.say(pane, " ".join([
                f"{transcripts.WATCH}{sha[:8]}, session {nn}'s push: {said}",
                *(line for line, _ in got), f"Each is in a file you wrote: {named}.", WEIGH, THEIRS])):
            told.append(owner)
        else:
            mine += [line for line, _ in got if line not in mine]
    if not told:
        return "\n".join([said, *mine, WEIGH, ROUTE]), told
    were = "was" if len(told) == 1 else "were"
    if not mine:
        return "\n".join([said, f"{sessions(told)} wrote every red's file, and {were} told.",
                          "Nothing deploys while GitHub reads red."]), told
    return "\n".join([said, *mine, WEIGH, ROUTE,
                      f"{sessions(told)} wrote the other reds' files, and {were} told."]), told


def keep(sha: str, nn: str, said: str, typed: bool, told: list) -> None:
    """One line in LOG: when, the commit, the session, the verdict, and
    each other session a red was typed into."""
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
    """One push watched to its verdict, typed and kept. False while another
    watch holds it, or once its line is kept, unless it is asked again."""
    with lock(sha) as mine:
        if not mine or (verdict(sha) and not again):
            return False
        try:
            said, reds, typed = report(sha, code)
            told = []
            if reds:
                said, told = tell(sha, nn, said, reds)
            if typed:
                # One line: a newline in a pane presses Return.
                line = f"{transcripts.WATCH}{sha[:8]}, your push: " + " ".join(said.splitlines())
                typed = panes.say(pane, line)
            keep(sha, nn, said, typed, told)
        except Exception:
            with open(ERRORS, "a") as f:
                f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {sha[:8]}\n{traceback.format_exc()}")
            raise
    return True


def start(sha: str, nn: str) -> tuple:
    """The words a push's own watch was started with, read again: its pane
    by its session, and whether it changes code by the proof it started."""
    return panes.pane_of(nn) or "", os.path.isfile(os.path.join(PROOFS, sha[:8] + ".log"))


def wait(sha: str) -> str:
    """The line a push's verdict is kept as, waited for. The watch gone, this
    reads GitHub itself."""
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
    """1100's timer, for good: each push of the last hours whose watch is gone is watched again."""
    while True:
        try:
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
