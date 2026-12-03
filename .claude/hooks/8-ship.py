#!/usr/bin/env python3
"""8-ship.py — the hook behind /8-ship.

    /8-ship         commit everything
    /8-ship push    commit everything, then push

Everything means everything tracked or untracked, .claude/ included, minus
what .gitignore already refuses.

The project's branch is the only branch: the one .claude/project.json
names, work when it names none. Anything else is refused.

A project holding .claude/tools/export.py, the tool copying its layer out,
hears one line more after a commit: how many layer files changed since
the last export, as the export's changes() counts them, or the sentence
it refuses with. A project without it hears nothing more.

A project naming hooks under "AfterShip", in .claude/project.json, has
them run after each commit, through hooks/own-hooks.py. Each reads the
commit and its paths on stdin, and its last line joins the ship's answer.

A project holding .claude/tools/agenda-copy.py has it run before each
commit: it copies my agenda where git keeps it, and its line joins the
ship's answer.

A push aimed at the layer's public repository is refused: a project
started from the layer can still track it.

Before it pushes, the ship runs gitleaks over the commits it is about to
push, with the project's own .gitleaks.toml, then GitHub's Lint lines the
push's changed paths pick: node code/checks/push-lint.ts. No test runs here:
the push returns within a minute, and the tests run after it. Either
fails → nothing is pushed, its commit stays, and each finding is named:
the file and line gitleaks flagged, or each red Lint line, its last lines
under it. A red Lint line holds only its own session: when every red
line names its files, and the pushing session's transcript wrote none of
them, the push goes, and its answer names each file and the running
session that wrote it. GitHub then reads that push red. gitleaks missing
→ it says how to install it, and pushes nothing. A push changing no code, only files under the proof's NOT_CODE
folders, runs no lint. A project with no push-lint.ts pushes on the scan
alone: the layer serves other projects. A plain /8-ship, which never
pushes, runs neither.

A push keeps its own seconds in SHIPS, from its scan to its landing or
its refusal: 1100's Tests tab draws its bar from them while it runs.

Once the push lands, tools/push-watch.py watches GitHub's checks on it,
started here and left running alone: a red, or a green to deploy, is
typed into the pushing session's pane once they end, and 1100's Tests
tab shows the push under that session meanwhile. A project with no
.github/workflows/ starts no watch.

A push changing code also starts the proof a push runs, left running
alone: node code/checks/proof.ts --after-push, the real tests and looks.
Its standing names the pushing session, so a red marks it on 1100's
Tests tab; its output goes to PUSHED_LOGS, one file per commit. A
project with no proof file starts none.
"""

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
import hook  # noqa: E402
import project  # noqa: E402

TRIGGER = "/8-ship"
BRANCH = project.BRANCH
TRAILER = project.TRAILER
# GitHub's Lint lines a push's changed paths pick, its base named after it.
LINT_FILE = os.path.join("code", "checks", "push-lint.ts")
LINT = ["node", LINT_FILE]
# What push-lint.ts writes under a red line, once per file its output names.
NAMES = "  file · "
# What a push says when lint is red on files its session never wrote.
PASSED = "Lint is red on other sessions' files alone, so the push went. GitHub reads it red:"

# The proof's own file, whose NOT_CODE names the folders holding no code.
PROOF_FILE = os.path.join("code", "checks", "proof.ts")
# What watches GitHub's checks once the push lands, and the line saying so.
WATCH = os.path.join(hook.ROOT, ".claude", "tools", "push-watch.py")
WATCHING = ("GitHub's checks are watched: a red, or a green to deploy, "
            "is typed here once they end.")
# Where the proof a push starts writes, one file per commit, and the line saying so.
PUSHED_LOGS = os.path.join(".claude", "state", "proof", "pushes")
PROVING = "The real tests and looks run now, by themselves: {log}."
# Each push's own seconds here, its scan, lint and push: one line as it
# starts, one as it ends. 1100's Tests tab draws the push's bar from them.
SHIPS = os.path.join(".claude", "state", "8-ship", "ships")


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", hook.ROOT, *args],
                          capture_output=True, text=True)


def scan(base: str) -> str:
    """What gitleaks flags in the commits after `base`, or ""."""
    if not shutil.which("gitleaks"):
        return "gitleaks is not installed on this Mac. Install it: brew install gitleaks."
    config = os.path.join(hook.ROOT, ".gitleaks.toml")
    # Run from the root: gitleaks reads .gitleaksignore from where it runs.
    r = subprocess.run(["gitleaks", "git", "--redact", "--no-banner", "--log-level", "error",
                        *(["--config", config] if os.path.isfile(config) else []),
                        f"--log-opts={base}..HEAD", "--report-format", "json", "--report-path", "-", "."],
                       cwd=hook.ROOT, capture_output=True, text=True)
    if r.returncode == 0:
        return ""
    try:
        found = json.loads(r.stdout or "[]")
    except ValueError:
        found = []
    if not found:
        return f"The secret scan failed: {last_line(r)}"
    return "\n".join(["The secret scan flagged:",
                      *(f"- {f['File']}, line {f['StartLine']}: {f['RuleID']}, in commit {f['Commit'][:8]}"
                        for f in found)])


def not_code() -> tuple:
    """The folders the proof counts as no code, read from its own NOT_CODE,
    or none where no proof file names them."""
    try:
        with open(os.path.join(hook.ROOT, PROOF_FILE)) as f:
            block = re.search(r"const NOT_CODE = \[(.*?)\];", f.read(), re.S)
    except OSError:
        return ()
    return tuple(re.findall(r'"([^"]+)"', block[1])) if block else ()


def changes_code(base: str) -> bool:
    """Whether the commits after `base` change a file outside the proof's
    no-code folders."""
    skip = not_code()
    paths = git("diff", "--name-only", f"{base}..HEAD").stdout.splitlines()
    return any(p and not (skip and p.startswith(skip)) for p in paths)


def writers(files: set, session_id: str):
    """Who wrote each of `files`, by the running sessions' transcripts: ""
    for the pushing session, another's number, and no entry for a file no
    running session wrote. None when the pushing session or its transcript
    is not known: nothing then says a red file is not its own."""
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


def lint(base: str, session_id: str) -> tuple:
    """Why lint holds the push, then what it says of a push it lets go, each
    "" when it has nothing to say: GitHub's Lint lines the commits after
    `base` pick, in a project holding push-lint.ts, for a push changing
    code. A red holds the push unless every red line names its files, and
    the pushing session wrote none of them."""
    if not os.path.isfile(os.path.join(hook.ROOT, LINT_FILE)) or not changes_code(base):
        return "", ""
    try:
        r = subprocess.run([*LINT, base], cwd=hook.ROOT, capture_output=True, text=True)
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
    named = {file for red in reds for file in red}
    whose = writers(named, session_id)
    if whose is None or "" in whose.values():
        return said, ""
    return "", "\n".join([PASSED, *(
        f"- {file}, " + (f"session {whose[file]}'s" if file in whose else "no running session's")
        for file in sorted(named))])


def watch(sha: str, session_id: str, code: bool) -> str:
    """GitHub's checks on `sha`, handed to tools/push-watch.py, which runs
    on alone once this hook ends: the line saying so, or "" in a project
    holding no workflows or no watcher."""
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
    """One line of this push in SHIPS: `starts`, then `pushed <commit>` or
    `refused` with its seconds since `began`, under its session's number,
    a refusal's reason last, in a few words: the Tests tab shows it."""
    import registry
    path = os.path.join(hook.ROOT, SHIPS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    took = f"{round(time.time() - began)}s · " if began else ""
    with open(path, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} · {how} · {took}"
                f"session {registry.number_of(session_id) or '--'} · pid {os.getpid()}"
                f"{' · ' + why if why else ''}\n")


def reason(held: str) -> str:
    """Why the scan or lint held a push, in one short line: what the
    secret scan flagged, or the red lint line and its first file. Its
    whole words go to the chat."""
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


def prove(sha: str) -> str:
    """The proof a push runs, started on `sha`'s push and left running
    alone: the line saying so, or "" in a project holding no proof file."""
    if not os.path.isfile(os.path.join(hook.ROOT, PROOF_FILE)):
        return ""
    os.makedirs(os.path.join(hook.ROOT, PUSHED_LOGS), exist_ok=True)
    log = os.path.join(PUSHED_LOGS, f"{sha[:8]}.log")
    with open(os.path.join(hook.ROOT, log), "w") as out:
        # The session's own Claude: the proof outlives this hook, so its
        # standing names the session by it.
        env = {**os.environ, "PROOF_ABOVE": os.environ.get("CLAUDE_PID") or str(os.getppid()),
               "PROOF_STARTED_BY": "push"}  # the proof refuses any other start
        subprocess.Popen(["node", PROOF_FILE, "--after-push"], cwd=hook.ROOT, env=env,
                         stdin=subprocess.DEVNULL, stdout=out, stderr=out, start_new_session=True)
    return PROVING.format(log=log)


def message(lines: list) -> str:
    """A commit message built from the change itself.

    No model reads this diff, so the message states what moved rather than
    what it means. Areas are the top folder of each path, in the order git
    reports them.
    """
    areas, added, changed, deleted = [], 0, 0, 0
    for line in lines:
        code, path = line[:2], line[3:].strip().strip('"')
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


def last_line(r: subprocess.CompletedProcess) -> str:
    text = (r.stderr or r.stdout).strip().splitlines()
    return text[-1] if text else "no reason given"


def since_export() -> str:
    """How many layer files changed since the last export, the export's
    refusal, or "" where nothing can count them."""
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


def after_ship(lines: list) -> str:
    """What the project's own AfterShip hooks say of a commit just made, or
    "". hooks/own-hooks.py runs them, handed the committed paths."""
    if not lines or not project.HOOKS.get("AfterShip"):
        return ""
    event = {"hook_event_name": "AfterShip", "commit": git("rev-parse", "HEAD").stdout.strip(),
             "paths": [x for x in git("show", "--name-only", "--format=", "HEAD").stdout.splitlines() if x]}
    r = subprocess.run([sys.executable, os.path.join(hook.ROOT, ".claude", "hooks", "own-hooks.py")],
                       input=json.dumps(event), capture_output=True, text=True)
    said = (r.stdout or r.stderr).strip().splitlines()
    return said[-1] if said else ""


def agenda_copy() -> str:
    """The line tools/agenda-copy.py says as it copies my agenda, or "" in
    a project without it. It never stops the ship."""
    path = os.path.join(hook.ROOT, ".claude", "tools", "agenda-copy.py")
    if not os.path.isfile(path):
        return ""
    r = subprocess.run([sys.executable, path], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else f"My agenda's copy failed: {last_line(r)}"


def main() -> None:
    args = hook.words(TRIGGER)
    word = args.first()
    if word not in ("", "push"):
        hook.done("Say `/8-ship` or `/8-ship push`. Nothing else.")

    here = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if here != BRANCH:
        hook.done(f"On branch {here}, not {BRANCH}. Nothing was committed.")

    copied = agenda_copy()
    lines = [x for x in git("status", "--porcelain").stdout.splitlines() if x]
    dirty = len(lines)

    # A clean tree still has commits to push. Committing is what is optional
    # here, not pushing, so nothing returns early on an empty status.
    if lines:
        git("add", "-A")
        fd, path = tempfile.mkstemp(suffix=".gitmsg")
        with os.fdopen(fd, "w") as f:
            f.write(message(lines))
        r = git("commit", "-F", path)
        os.remove(path)
        if r.returncode != 0:
            hook.done(f"Commit refused: {last_line(r)}")
    after = after_ship(lines)

    if word != "push":
        if not dirty:
            hook.done("Nothing to ship." + (f"\n{copied}" if copied else ""))
        layer = since_export()
        hook.done(f"{count(dirty, 'path')} successfully committed to {BRANCH}."
                  + "".join(f"\n{said}" for said in (copied, layer, after) if said))

    ahead = [x for x in git("log", "--oneline", "@{u}..HEAD").stdout.splitlines() if x]
    if not ahead:
        hook.done("Nothing to push.")

    if project.to_layer(hook.ROOT):
        hook.done(f"The push was refused: {BRANCH} pushes to the layer's public repository. "
                  f"Point it at this project's own: git branch --set-upstream-to origin/{BRANCH}.")
    session_id, began = args.event.get("session_id", ""), time.time()
    kept("starts", session_id)
    linted, passed = lint("@{u}", session_id)
    held = "\n".join(x for x in (scan("@{u}"), linted) if x)
    if held:
        kept("refused", session_id, began, reason(held))
        hook.done(f"Nothing was pushed: {count(len(ahead), 'commit')} kept on {BRANCH}.\n{held}")
    code = changes_code("@{u}")  # read before the push moves @{u}
    r = git("push")
    if r.returncode != 0:
        kept("refused", session_id, began, f"git push failed: {last_line(r)}"[:120])
        hook.done(f"The push was refused: {last_line(r)}")
    sha = git("rev-parse", "HEAD").stdout.strip()
    kept(f"pushed {sha[:8]}", session_id, began)
    watching = watch(sha, session_id, code)
    proving = prove(sha) if code else ""
    hook.done(f"{count(len(ahead), 'commit')} successfully pushed to {BRANCH}."
              + "".join(f"\n{x}" for x in (copied, passed, watching, proving) if x))


if __name__ == "__main__":
    main()
