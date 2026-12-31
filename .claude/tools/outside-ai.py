#!/usr/bin/env python3
"""outside-ai.py — an outside AI, opened or asked in this project, inside one lock this Mac holds."""
# The lock is macOS's own, sandbox-exec, around the AI and all it starts: lock() writes it, the same for every AI.
# Some AIs hand their commands to a helper their app left running, outside any lock (a window once
# read a vendor's key that way), so the lock shuts every local door but DOORS. It guards against a
# mistake, or bad words an AI read; it is no wall against an attacker.
# Two locks never nest on macOS, so each AI's own is turned off inside this one.
# /bin/ps never runs inside a lock: macOS refuses it. lib/ports.py asks macOS another way there,
# and INSIDE holds a ps for our code's tests. A login shell puts macOS's first again: AGENTS.md says what to type.

import argparse
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import ais  # noqa: E402
import fix as layer  # noqa: E402
import hear  # noqa: E402
import iterm  # noqa: E402
import mcp  # noqa: E402
import outside_talk  # noqa: E402
import panes  # noqa: E402
import ports  # noqa: E402
import prototype_asked  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOME = os.path.expanduser("~")

# company: its command, what opens it, what asks it before my words and after them.
TAKES = {
    "codex": ("codex", ["--no-daemon", "-s", "danger-full-access", "-a", "never"],
              ["exec", "-s", "danger-full-access"], []),
    "gemini": ("agy", ["--dangerously-skip-permissions"],
               ["-p"], ["--dangerously-skip-permissions"]),
    "grok": ("grok", ["--permission-mode", "bypassPermissions"],
             ["-p"], ["--permission-mode", "bypassPermissions"]),
}


def runs(word: str) -> list:
    """What starts one word: its account's own program, or a company's command alone."""
    company, _, n = word.partition("-")
    start = ais.listed(company).get(word, {}).get("start")
    if not start:
        return [TAKES[company][0]]
    return ["/usr/bin/python3", start, n] if start.endswith(".py") else [start, n]


# word: its name, its command, what runs it, then its company's own three.
AIS = {w: (ais.COMPANIES[c], TAKES[c][0], runs(w), *TAKES[c][1:])
       for c in TAKES for w in dict.fromkeys([c, *ais.words(c)])}
BIN = os.path.join(ROOT, ".claude", "tools", "outside-bin")
INSIDE = os.path.join(ROOT, ".claude", "tools", "inside-bin")
PLAIN = ("login", "logout", "update", "usage", "models", "whoami", "help", "--help", "-h", "--version", "-V")
# What no AI here may read: each .env file but its example, and the folders holding this Mac's own keys.
ENV, EXAMPLE = r"/(.*/)?\.env(\..*)?$", r"/(.*/)?\.env\.example$"
SECRETS = [os.path.join(ROOT, ".claude", "state", d) for d in ("door", "push", "accounts")] + [
    os.path.join(HOME, d) for d in (".ssh", ".aws", ".config/gh", ".cloudflared", ".project-setup", ".project-secrets",
                                  "project-secrets-backup")]
# What it may write, past this project: each AI's own folders, and the caches its tools fill.
OWN = [os.path.join(HOME, d) for d in (".codex", ".grok", ".gemini", ".cursor", ".cache", ".npm", "Library/Caches")]
for company in ais.LISTS:
    for account in ais.listed(company).values():
        folder = account["folder"]
        if (folder not in OWN and os.path.commonpath([HOME, folder]) != folder
                and os.path.commonpath([ROOT, folder]) not in (ROOT, folder)):
            OWN.append(folder)
# The local doors left open: names on the internet, the system's log, this Mac's test database, and the
# helper Grok's window starts for itself, inside the lock, named for its own process. Its app's is daemon.sock.
DOORS = ("/private/var/run/(mDNSResponder|syslog)", r"/private/tmp/\.s\.PGSQL", r"/.*/agent-host/daemon-[0-9]+\.sock$")
# What tells a seated AI its number, which AGENTS.md has it read, and its checks this project's folder.
SEAT, TOP = "LAYER_SESSION", "LAYER_ROOT"
# Seconds a seat has to start a turn, and a wait lasts: a session waiting longer loses its cache, lib/wake.py's LIMIT.
BEGINS, WAITS = 20, 50 * 60
# A seat's message on its way to another session, in its own folder, named by the call that leaves it, and its
# longest. Then what it leaves there to end itself.
LETTER, LONGEST, LEAVE = "message-out-{}.json", 2000, "leave"
# A lead's grant, by its seat: its session's id, in a folder no lock opens, so no AI grants itself one.
GRANTS = os.path.join(ROOT, ".claude", "state", "outside-lead")
# There too, the name of the one session granted ahead, for a launch page's row I press with no session beside me.
NEXT = "next"
# What watch() runs for a lead, outside its lock: each tool, and its verbs. Nothing else of this Mac's.
LEADS = {"launch.py": ("session",), "successor.py": ("take", "release", "close", "hand", "due"),
         "clarify-page.py": ("rule", "send", "answers"), "panes.py": ("say",), "transcript.py": ("wait", "new")}
# What a lead's launch never takes: another company's AI, words said to be mine, and a conversation of mine.
SHUT = ("--ai", "--mine", "--clone", "--agreed", "--chrome", "--number")
# Sessions a lead drives at once: this Mac's memory holds no more beside their tests.
MOST = 6
# What says a lead's work is over, in its folder, then the seconds its idle seat has before each line sending it on.
OVER, NUDGES = "lead-done.md", (120, 300, 900, 1800)
GO_ON = ("Night watch: your turn ended, and your folder holds no " + OVER + ". Read your night report, "
         "then go on with its next step. Nobody answers until morning.")
# What hands work to macOS, to run later and outside.
HANDERS = ("/bin/launchctl", "/usr/bin/crontab", "/usr/bin/at")
# A mission's objectives file, as its record names it.
MARKS = r"\.claude/state/sessions/\d{2}/missions/[\w-]+-objectives\.md"
# A seat's browser servers: the Chrome one hands its window to my running Chrome through its singleton socket;
# Playwright talks to its own hidden browser through sockets under the temp folder, pw-<hash>.
BROWSER_DOORS = (r"/private/var/folders/.*/com\.google\.Chrome\.[^/]+/SingletonSocket$",
                 r"/private/(var/folders/.*/T|tmp)/pw-[0-9a-f]+/.*\.sock$")


def lock(seat: str = "") -> str:
    """The lock, as sandbox-exec reads it. A later line wins over an earlier one."""
    paths = lambda kind, each: " ".join(f'({kind} {json.dumps(p, ensure_ascii=False)})' for p in each)
    made = os.path.join(ROOT, "code", "prototypes")
    mine = [registry.folder(seat), made] if seat else [made]
    record = (registry.loaded(os.path.join(registry.folder(seat), registry.RECORD)) or {}) if seat else {}
    # My library is for me alone, so a Codex session writes it: no Claude one writes its pages again.
    # It builds in its own copies alone, which Claude reviews and brings in: tools/build-copy.py's, and tools/fix.py's.
    if ais.company(record) == "codex":
        mine += [os.path.join(ROOT, "library"), ais.build_copy(seat), layer.home(ROOT, seat)]
    # A console's change is drawn in a copy of my code, whoever draws it: the prototyping recipe's step 2.
    elif prototype_asked.draws(seat):
        mine.append(ais.build_copy(seat))
    # A team's mission marks its own objectives, in its lead's folder: that one file opens, lib/launch.py's seated().
    marks = record.get("objectives", "")
    marks = [os.path.join(ROOT, marks)] if re.fullmatch(MARKS, marks) else []
    return "\n".join([
        "(version 1)", "(allow default)",
        f'(deny file-write* (subpath "{HOME}"))',
        f'(allow file-write* {paths("subpath", [*mine, *OWN])} {paths("literal", marks)})',
        f'(deny file-write* (subpath "{made}/node_modules"))',
        f'(deny file-write* (subpath "{ROOT}/.git"))',
        f'(deny file-read* file-write* (regex #"^{re.escape(ROOT)}{ENV}") {paths("subpath", SECRETS)})',
        f'(allow file-read* (regex #"^{re.escape(ROOT)}{EXAMPLE}"))',
        "(deny network-outbound (remote unix-socket))",
        "(allow network-outbound " + " ".join(f'(remote unix-socket (path-regex #"^{p}"))'
                                              for p in (*DOORS, *BROWSER_DOORS)) + ")",
        "(deny appleevent-send)", "(deny lsopen)",
        f'(deny process-exec {paths("literal", HANDERS)})'])


def locked(command: list, seat: str = "") -> list:
    """COMMAND, as it runs inside the lock: INSIDE's programs stand in there for those macOS refuses."""
    return ["/usr/bin/sandbox-exec", "-p", lock(seat),
            "/usr/bin/env", f"PATH={INSIDE}{os.pathsep}{os.environ['PATH']}", *command]


# ---- a seat's AI, and its status ------------------------------------------------

def browsers() -> list:
    """Each browser server a Claude session may have, as Codex's -c settings, so a seat browses as Claude does."""
    # A Claude session carries my Chrome's servers only when launched to click; a seat clicks itself.
    servers = mcp.servers(ROOT)
    # Claude's own names, said in the seat's: Codex hands a server only the variables env_vars lists.
    # Its pictures land in its own folder, the one the lock lets it write. Chromium cannot start its own
    # sandbox inside the lock's, so the hidden one runs without: the lock still holds it.
    def said(a: str) -> str:
        return (a.replace(".claude/state/playwright-mcp/$CLAUDE_CODE_SESSION_ID", f".claude/state/sessions/${SEAT}/playwright-mcp")
                 .replace("$CLAUDE_PROJECT_DIR", f"${TOP}").replace("--headless", "--headless --no-sandbox"))
    out = []
    for name, s in servers.items():
        out += ["-c", f"mcp_servers.{name}.command={json.dumps(s['command'])}",
                "-c", f"mcp_servers.{name}.args=[{', '.join(json.dumps(said(a)) for a in s.get('args', []))}]",
                "-c", f'mcp_servers.{name}.env_vars=["{TOP}", "{SEAT}"]']
    return out


def instructions() -> list:
    """CLAUDE.md and each rule file, whole, as Codex's -c setting: what a Claude session starts with already read."""
    # Codex loads AGENTS.md alone on its own. JSON's string is TOML's, once its own characters stay unescaped.
    rules = sorted(glob.glob(os.path.join(ROOT, ".claude", "rules", "**", "*.md"), recursive=True))
    parts = []
    for path in [os.path.join(ROOT, "CLAUDE.md"), *rules]:
        with open(path, encoding="utf-8") as f:
            parts.append(f"Contents of {os.path.relpath(path, ROOT)}:\n\n{f.read()}")
    return ["-c", "developer_instructions=" + json.dumps("\n\n".join(parts), ensure_ascii=False)]


def seated(word: str, seat: str, sid: str, model: str, effort: str, words: str) -> list:
    """What a seat adds to what opens its AI: its model, its effort, what lets its status be read, its first message."""
    company = word.split("-")[0]
    if company == "codex":
        return ([*(["-m", model] if model else []), *(["-c", f'model_reasoning_effort="{effort}"'] if effort else []),
                 *instructions(), *browsers(), *([words] if words else [])])
    if company == "grok":
        return (["-s", sid, *(["-m", model] if model else []), *(["--effort", effort] if effort else []),
                 *([words] if words else [])])
    # Gemini names a model by its effort. Its status line is handed its state: kept, then drawn as it always is.
    try:
        with open(os.path.join(HOME, ".gemini", ais.folder(word), "settings.json"), encoding="utf-8") as f:
            line = json.load(f)["statusLine"]["command"]
    except (OSError, ValueError, KeyError, TypeError):
        line = "cat >/dev/null"
    line = f"tee {shlex.quote(os.path.join(registry.folder(seat), registry.STATE))} | {line}"
    return (["--settings", json.dumps({"statusLine": {"type": "command", "command": line}}),
             *(["--model", "-".join(filter(None, (model, effort)))] if model else ["--effort", effort] if effort else []),
             *(["-i", words] if words else [])])


class CodexSigns:
    """Codex writes each conversation to one file of its own, a line as a turn starts, and one as it ends."""
    STARTS, ENDS = b'"task_started"', (b'"task_complete"', b'"turn_aborted"')

    def __init__(self, run: dict, word: str, words: str):
        self.sessions, self.since = os.path.join(ais.folder(word), "sessions"), run["startedAt"] / 1000
        self.words, self.file, self.on = words, None, False

    def files(self) -> list:
        if self.file:
            return [self.file.name]
        day = os.path.join(self.sessions, time.strftime("%Y/%m/%d"))
        made = [f for f in glob.glob(os.path.join(day, "rollout-*.jsonl")) if registry.born(f) >= self.since]
        month = os.path.dirname(day)
        return [self.sessions, os.path.dirname(month), month, day, *sorted(made, key=registry.born)]

    def busy(self) -> bool:
        if not self.file and (path := outside_talk.codex_file(self.sessions, self.since, self.words)):
            self.file = open(path, "rb")
        while self.file:
            at, line = self.file.tell(), self.file.readline()
            if not line.endswith(b"\n"):
                self.file.seek(at)
                break
            head = line[:400]
            if b'"event_msg"' in head:
                self.on = self.STARTS in head or self.on and not any(e in head for e in self.ENDS)
        return self.on


class GrokSigns:
    """Grok logs every session's turns in one file, a line as each starts, and one as it ends, naming its session."""
    LOG = os.path.join(HOME, ".grok", "logs", "unified.jsonl")
    STARTS, ENDS = b'"agent-host live turn started"', (b'"agent-host live turn settled"', b'"turn.complete"')

    def __init__(self, run: dict, word: str, words: str):
        self.sid, self.on = run["sessionId"].encode(), False
        self.at = os.path.getsize(self.LOG) if os.path.exists(self.LOG) else 0

    def files(self) -> list:
        return [os.path.dirname(self.LOG), self.LOG]

    def busy(self) -> bool:
        try:
            with open(self.LOG, "rb") as f:
                # A log started over is read from its top.
                self.at = self.at if self.at <= os.path.getsize(self.LOG) else 0
                f.seek(self.at)
                for line in f:
                    if not line.endswith(b"\n"):
                        break
                    self.at += len(line)
                    if self.sid in line:
                        self.on = self.STARTS in line or self.on and not any(e in line for e in self.ENDS)
        except OSError:
            pass  # not written yet
        return self.on


class GeminiSigns:
    """Gemini hands its state to its status line each time it moves: seated() keeps it."""

    def __init__(self, run: dict, word: str, words: str):
        self.path, self.on = os.path.join(registry.folder(registry.number_of(run["sessionId"])), registry.STATE), False

    def files(self) -> list:
        return [self.path]

    def busy(self) -> bool:
        try:
            with open(self.path, encoding="utf-8") as f:
                self.on = json.load(f).get("agent_state") in ("working", "tool_use")
        except (OSError, ValueError):
            pass  # not written yet, or half written
        return self.on


SIGNS = {"codex": CodexSigns, "grok": GrokSigns, "gemini": GeminiSigns}


def publish(run: dict, status: str) -> None:
    """One seat's status file, as Claude Code writes its own."""
    now = int(time.time() * 1000)
    run.update(status=status, updatedAt=now, statusUpdatedAt=now)
    registry.write_whole(os.path.join(ais.RUNS, f"{run['pid']}.json"), json.dumps(run) + "\n")


def watch(pid: int, word: str, words: str) -> None:
    """Keep the status of the AI running as PID, heard, until it ends. Its files go with it."""
    with open(os.path.join(ais.RUNS, f"{pid}.json"), encoding="utf-8") as f:
        run = json.load(f)
    signs = SIGNS[word.split("-")[0]](run, word, words)
    # Its number and its pane are read once, here: its own lock lets it write its record.
    seat = registry.number_of(run["sessionId"])
    pane, home = registry.entries()[seat]["pane"], registry.folder(seat)
    if not iterm.name(pane, run["name"], hold=True):
        print(f"The pane kept its own name: {iterm.why()}", file=sys.stderr, flush=True)
    letters = lambda: sorted(glob.glob(os.path.join(home, LETTER.format("*"))))
    leaves = lambda: os.path.exists(os.path.join(home, LEAVE))
    standing = lambda: [p for p in [*signs.files(), home] if os.path.exists(p)]
    since, nudged = time.time(), 0
    os.environ["CLAUDE_PID"] = str(pid)  # what lib/panes.py's me() finds its pane by, for each command run for it
    while ports.alive(pid):
        status, was = "busy" if signs.busy() else "idle", standing()
        if status != run["status"]:
            publish(run, status)
            # A turn that worked a while is no stuck one: its seat is sent on soon again.
            nudged = 0 if status == "idle" and time.time() - since > NUDGES[1] else nudged
            since = time.time()
        ahead = 3600.0
        if status == "idle" and leads(seat, run["sessionId"]) and not os.path.exists(os.path.join(home, OVER)):
            ahead = since + NUDGES[min(nudged, len(NUDGES) - 1)] - time.time()
            if ahead <= 0:
                panes.say(pane, GO_ON, by=seat, to=seat)
                since, nudged, ahead = time.time(), nudged + 1, 60.0
        for letter in letters():
            carry(letter, seat, run["sessionId"])
        if leaves():
            leave(pid, seat, run["sessionId"], pane)
            break
        hear.until(lambda: not ports.alive(pid) or signs.busy() != (status == "busy") or standing() != was
                   or bool(letters()) or leaves(), files=was, pids=[pid], seconds=min(ahead, 60.0 if leads(seat, run["sessionId"]) else 3600.0))
    iterm.name(pane, "", free=True)
    for path in [p for name in (pid, run["sessionId"]) for p in glob.glob(os.path.join(ais.RUNS, f"{name}.*"))]:
        os.remove(path)


def leave(pid: int, seat: str, sid: str, pane: str) -> None:
    """End seat SEAT on its own ask, as Claude's /9-stop ends its own: its process, its seat and folder, its pane."""
    time.sleep(2)  # its last words reach the screen
    ports.end(pid)
    registry.end(seat, sid)
    ports.gone([pid], 5)
    iterm.close(pane)


def carry(letter: str, seat: str, sid: str) -> None:
    """Type one line a seat left for another session into its pane, and leave it the answer."""
    # The line always opens with who says it, so it never reads as my own words or starts a command.
    # panes.py say refuses the rest.
    try:
        with open(letter, encoding="utf-8") as f:
            d = json.load(f)
        if "run" in d:
            os.remove(letter)
            # A launch or a wait lasts minutes: the seat's status goes on beside it.
            threading.Thread(target=run_for, args=(letter, d, seat, sid), daemon=True).start()
            return
        to, line = str(d["to"]), " ".join("".join(c if c.isprintable() else " " for c in str(d["line"])).split())
    except (OSError, ValueError, KeyError, TypeError):
        to, line = "", ""
    if not re.fullmatch(r"\d{2}", to) or to == seat or not line or len(line) > LONGEST:
        said = f"Nothing was typed: a message names another session's two digits, and holds 1 to {LONGEST} characters."
    else:
        r = subprocess.run([sys.executable, os.path.join(ROOT, ".claude", "tools", "panes.py"), "say", "--to", to, "--line",
                            f"Session {seat} says: {line}"], capture_output=True, text=True,
                           env={**os.environ, "CLAUDE_CODE_SESSION_ID": sid})
        said = r.stderr.strip() or (f"Typed into session {to}'s pane." if r.returncode == 0 else "It was not typed.")
    os.remove(letter)
    registry.write_whole(letter + ".answer", said + "\n")


def leads(seat: str, sid: str) -> bool:
    """Whether SEAT's session holds my grant to lead."""
    try:
        with open(os.path.join(GRANTS, seat), encoding="utf-8") as f:
            return f.read().strip() == sid
    except OSError:
        return False


def shut_to(words: list, seat: str) -> str:
    """Why lead SEAT may not run WORDS, a tool then its arguments, or ""."""
    tool, verb = (*words, "", "")[:2]
    if verb not in LEADS.get(tool, ()):
        return "Refused: a lead runs " + "; ".join(f"{t} {'|'.join(v)}" for t, v in LEADS.items()) + "."
    # argparse takes a flag cut short, so any beginning of a shut one is shut too.
    flags = [w.split("=")[0] for w in words if w.startswith("--")]
    driven = set(successor.taken(seat))
    if tool == "launch.py":
        if bad := [f for f in flags if any(s.startswith(f) for s in SHUT)]:
            return f"Refused: a lead's launch takes no {bad[0]}."
        if "--work" not in words or ["--for", "help"] not in [words[i:i + 2] for i in range(len(words))]:
            return 'Refused: a lead launches with --work "<its chart row>" --for help.'
        if "--account" not in words:
            return "Refused: a lead's launch names its --account, the one my words gave."
        if len(live := driven & set(registry.entries())) >= MOST:
            return f"Refused: {len(live)} sessions run, and {MOST} is the most. Close one first."
    elif tool == "successor.py":
        if verb in ("close", "hand"):
            if [w for f, w in zip(words, words[1:]) if f == "--by"] != [seat] or any(f != "--by" and "--by".startswith(f) for f in flags):
                return f"Refused: {verb} takes --by {seat}, once."
        elif words[2:3] != [seat]:
            return f"Refused: {verb} opens on your own number, {seat}."
    elif tool == "clarify-page.py" and verb != "answers" and (words[2:3] or [""])[0] not in driven:
        return "Refused: you rule and send only a wave of a session you drive."
    elif tool == "panes.py" and not {w for f, w in zip(words, words[1:]) if f == "--to"} <= driven:
        return "Refused: you type only to a session you drive."
    return ""


def run_for(letter: str, d: dict, seat: str, sid: str) -> None:
    """Run one command a lead left, outside its lock, and leave it what it printed."""
    try:
        words = [str(w) for w in d["run"]]
        why = shut_to(words, seat) if leads(seat, sid) else "Refused: I granted you no lead."
        if not why:
            r = subprocess.run([sys.executable, os.path.join(ROOT, ".claude", "tools", words[0]), *words[1:]], cwd=ROOT,
                               input=str(d.get("stdin") or ""), capture_output=True, text=True, timeout=WAITS + 300,
                               env={**os.environ, "CLAUDE_CODE_SESSION_ID": sid})
            why = "\n".join(x for x in (r.stdout.strip(), r.stderr.strip(), f"exit {r.returncode}") if x)
    except Exception as e:  # said to the lead, never lost with its thread
        why = f"It did not run: {type(e).__name__}: {e}"
    registry.write_whole(letter + ".answer", why + "\n")


def lead(words: list) -> None:
    """A lead's command, from inside its lock: left for watch(), which runs it outside. Its words' stdin rides along."""
    seat = os.environ.get(SEAT, "")
    if not seat:
        sys.exit("Only an AI holding a number leads.")
    letter = os.path.join(registry.folder(seat), LETTER.format(os.getpid()))
    answer = letter + ".answer"
    # Only a verb reading words waits on stdin: Codex leaves it open, and a launch would hang on it.
    said = sys.stdin.read() if "--feedback" in words or "--note" in words else ""
    registry.write_whole(letter, json.dumps({"run": words, "stdin": said}))
    if not hear.until(lambda: os.path.exists(answer), files=[registry.folder(seat)], seconds=WAITS + 360):
        sys.exit("No answer came. Look before you run it again.")
    with open(answer, encoding="utf-8") as f:
        said = f.read().strip()
    os.remove(answer)
    print(said)
    sys.exit(0 if said.endswith("exit 0") else 1)


def granted_ahead(record: dict) -> None:
    """The lead I granted ahead, given to the Codex session RECORD as it opens, once, when its name is the one told."""
    ahead = os.path.join(GRANTS, NEXT)
    try:
        with open(ahead, encoding="utf-8") as f:
            name = f.read().strip()
    except OSError:
        return
    if name and ais.company(record) == "codex" and record.get("title") == f"{record['number']}-{name}":
        os.remove(ahead)
        registry.write_whole(os.path.join(GRANTS, record["number"]), record["session_id"] + "\n")


def grant(seat: str) -> None:
    """Grant seat SEAT the lead, for as long as its session holds it. A lock refuses this write."""
    if not seat.isdigit():
        registry.write_whole(os.path.join(GRANTS, NEXT), registry.kebab(seat) + "\n")
        return print(f"The next Codex session named {registry.kebab(seat)} leads, from its start.")
    seat = f"{int(seat):02d}"
    record = registry.entries().get(seat) or {}
    if ais.company(record) != "codex":
        sys.exit(f"Session {seat} is no Codex session.")
    registry.write_whole(os.path.join(GRANTS, seat), record["session_id"] + "\n")
    print(f"Session {seat} leads now.")


def say(to: str, line: str) -> None:
    """A seated AI's message to another session, from inside its lock: left for watch(), which types it outside."""
    seat = os.environ.get(SEAT, "")
    if not seat:
        sys.exit("Only an AI holding a number sends one.")
    letter = os.path.join(registry.folder(seat), LETTER.format(os.getpid()))
    answer = letter + ".answer"
    registry.write_whole(letter, json.dumps({"to": to, "line": line}))
    if not hear.until(lambda: os.path.exists(answer), files=[registry.folder(seat)], seconds=40):
        sys.exit("No answer came: say the message did not go.")
    with open(answer, encoding="utf-8") as f:
        print(f.read().strip())
    os.remove(answer)


def take_seat(seat: str, word: str, words: str) -> dict:
    """This process, which the AI becomes, published as session SEAT's, its watch started. Its record."""
    path = os.path.join(registry.folder(seat), registry.RECORD)
    record = registry.loaded(path)
    if not record or not record.get("session_id"):
        sys.exit(f"Refused: session {seat} has no record. lib/launch.py writes it.")
    pid = os.getpid()
    registry.write({**record, "pid": pid})
    granted_ahead(record)
    publish({"pid": pid, "sessionId": record["session_id"], "cwd": os.getcwd(), "startedAt": int(time.time() * 1000),
             "procStart": ports.started([pid], fresh=True)[pid], "name": record.get("title") or seat}, "idle")
    # Its faults stand in RUNS/faults.log: nothing else would tell why a status froze.
    with open(os.path.join(ais.RUNS, "faults.log"), "a", encoding="utf-8") as faults:
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "watch", str(pid), word, words],
                         start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=faults)
    return record


def cut(record: dict) -> bool:
    """Whether a Gemini seat's week ran out in its last turn. Only its pane says so: its state file can lag behind."""
    if ais.company(record) != "gemini":
        return False
    lines = ["".join(run[0] for run in line) for line in iterm.screen(record.get("pane", ""))]
    asked = max((i for i, line in enumerate(lines) if line.startswith("> ")), default=-1)
    return bool(re.search(r"⚠ [^.]*quota reached", " ".join(line.strip() for line in lines[asked + 1:])))


def wait(seats: list) -> None:
    """Hear the first of SEATS to end its turn, and say which, with its folder's files."""
    # A session runs it in the background, so that end wakes it. One just launched or just typed to
    # has BEGINS seconds to start working.
    held = registry.entries()
    runs = {n: registry.claude_records(fresh=True).get((held.get(n) or {}).get("session_id")) for n in seats}
    path = lambda n: os.path.join(ais.RUNS, f"{runs[n]['pid']}.json")
    now = lambda n: (registry.loaded(path(n)) or {}).get("status", "ended") if runs[n] else "ended"
    files, pids = [path(n) for n in seats if runs[n]], [runs[n]["pid"] for n in seats if runs[n]]
    began, start = set(), time.time()

    def over() -> list:
        """Each seat ended, or idle after a turn seen. Past BEGINS, one no turn was seen of counts too, said so."""
        began.update(n for n in seats if now(n) == "busy")
        return [n for n in seats if now(n) == "ended"
                or now(n) != "busy" and (n in began or time.time() - start >= BEGINS)]
    done = hear.until(lambda: bool(over()), files, pids, BEGINS) or hear.until(lambda: bool(over()), files, pids, WAITS)
    for n in over() if done else seats:
        home = registry.folder(n)
        left = [os.path.relpath(f, ROOT) for f in registry.files(n)]
        seen = "" if n in began or now(n) == "ended" else f", no turn seen in {BEGINS} seconds"
        seen = ", out of its week, its turn cut short" if cut(held.get(n) or {}) else seen
        print(f"{n} · {now(n)}{seen} · " + (", ".join(left) or f"nothing in {os.path.relpath(home, ROOT)}"))


def by_hand(word: str) -> str:
    """The number an AI I typed myself takes: the lowest free side one, its record written as a launch writes it."""
    import launch
    import panes
    n = next((c for c in launch.free() if registry.reserve(c)), "")
    if not n:
        sys.exit("No number is free. Nothing was opened.")
    company = word.split("-")[0]
    launch.seated({"n": n, "name": company, "ai": word}, panes.me())
    for left in (registry.RESERVED, registry.FIRST):
        os.remove(os.path.join(registry.folder(n), left))
    return n


USAGE = """\
  outside-ai.py open codex [ARG ...]     its own window, in this pane, on the lowest free number: my typed word
  outside-ai.py open codex-1 --seat 07 [--model M] [--effort E] ["first message"]
                                         the same, as numbered session 07
  outside-ai.py ask codex FILE           one job, with no window: FILE is its words; its answer is printed
  outside-ai.py wait 07 [08 ...]         ends as the first of these seats ends its turn, and says what it left
  outside-ai.py say 02 "one paragraph"    run by a seated AI: its message, typed into session 02's pane, signed
  outside-ai.py leave                    run by a seated AI, on my /9-stop: its seat, folder and pane end
  outside-ai.py grant 07                 run outside any lock, on my word alone: Codex session 07 leads Claude ones
  outside-ai.py grant "night lead"       the same, ahead: the next Codex session of that name leads from its start
  outside-ai.py lead launch.py session … run by a lead: one command of LEADS, run outside its lock, its print handed back
  outside-ai.py names                    each AI here: its word, its name, and whether this Mac has it
  outside-ai.py watch PID WORD WORDS     a seat's own status, kept until it ends: open starts it

TAKES holds each company: its command, and what that takes to open and to ask. A new one is one line
there, one in lib/ais.py, and one file in BIN: my shell finds BIN first in this project, so its word
typed here opens it locked. A word of PLAIN after it, like login, runs as anywhere else. AIS holds
each word: a company's alone selects its first account available without naming it.

The lock reads this Mac, and writes code/prototypes/ and the AI's own folders, and with a seat that
session's folder too. A Codex session also writes library/, and its own copy of my code,
tools/build-copy.py's. It is refused SECRETS, git's folder, and
every other file of mine. The internet stays open, since each AI thinks on its maker's computers. It
also stops an AI typing into iTerm2, opening an app, or handing work to macOS. This Mac's own pages,
like 1100, still answer it.

A seat's AI publishes lib/ais.py's RUNS/<pid>.json, which lib/registry.py reads beside Claude Code's.
watch(), outside the lock, keeps its status from what the AI writes as a turn starts and ends, holds
the pane's name to the session's own, and types the one message the AI leaves for another session.
For a lead I granted, it also runs LEADS, and sends an idle one on until its folder holds OVER.
"""


def main() -> None:
    ap = argparse.ArgumentParser(description="An outside AI, opened or asked in this project, inside one lock this Mac holds.",
                                 epilog=USAGE, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="verb", required=True)
    o = sub.add_parser("open")
    o.add_argument("ai", choices=AIS)
    o.add_argument("rest", nargs=argparse.REMAINDER)
    a = sub.add_parser("ask")
    a.add_argument("ai", choices=AIS)
    a.add_argument("file")
    sub.add_parser("names")
    w = sub.add_parser("watch")
    w.add_argument("pid", type=int)
    w.add_argument("ai", choices=AIS)
    w.add_argument("words")
    sub.add_parser("wait").add_argument("seats", nargs="+", type=lambda n: f"{int(n):02d}")
    sub.add_parser("leave")
    sub.add_parser("grant").add_argument("seat")
    sub.add_parser("lead").add_argument("words", nargs=argparse.REMAINDER)
    y = sub.add_parser("say")
    y.add_argument("to")
    y.add_argument("line")
    args = ap.parse_args()
    if args.verb == "say":
        return say(args.to, args.line)
    if args.verb == "grant":
        return grant(args.seat)
    if args.verb == "lead":
        return lead(args.words)
    if args.verb == "leave":
        if not (seat := os.environ.get(SEAT, "")):
            sys.exit("Only an AI holding a number leaves one.")
        registry.write_whole(os.path.join(registry.folder(seat), LEAVE), "")
        return print(f"Session {seat} ends in seconds, its folder and its pane with it.")
    if args.verb == "wait":
        return wait(args.seats)
    if args.verb == "watch":
        return watch(args.pid, args.ai, args.words)
    # BIN's own files lead back here: past this line, each word is the AI itself.
    os.environ["PATH"] = os.pathsep.join(p for p in os.environ["PATH"].split(os.pathsep) if os.path.realpath(p) != BIN)

    if args.verb == "names":
        for word, (name, command, *_) in AIS.items():
            print(f"{word} · {name} · {'here' if shutil.which(command) else 'not on this Mac'}"
                  + (" · Named only" if ais.named_only(word) else ""))
        return
    if args.ai in ais.LISTS and not (args.verb == "open" and args.rest and args.rest[0] in PLAIN):
        choices = ais.words(args.ai, automatic=True)
        if choices:
            args.ai = choices[0]
        elif args.verb == "open" or ais.words(args.ai):
            sys.exit(f"No {args.ai} account available without naming one.")
    name, command, run, opens, before, after = AIS[args.ai]
    if not shutil.which(command):
        sys.exit(f"{name} is not on this Mac: no {command} command.")
    if args.verb == "open":
        if args.rest and args.rest[0] in PLAIN:
            os.execvp(run[0], [*run, *args.rest])
        if args.rest[:1] == ["--seat"]:
            s = argparse.ArgumentParser(prog="outside-ai.py open")
            s.add_argument("--seat", type=lambda n: f"{int(n):02d}")
            s.add_argument("--model", default="")
            s.add_argument("--effort", default="")
            s.add_argument("words", nargs="?", default="")
            mine = s.parse_args(args.rest)
            record = take_seat(mine.seat, args.ai, mine.words)
            seat = mine.seat
            added = seated(args.ai, seat, record["session_id"], mine.model, mine.effort, mine.words)
        else:
            seat = by_hand(args.ai)
            record = take_seat(seat, args.ai, "")
            added = [*seated(args.ai, seat, record["session_id"], "", "", ""), *args.rest]
        os.environ.update({SEAT: seat, TOP: ROOT})
        os.execv("/usr/bin/sandbox-exec", locked([*run, *opens, *added], seat))
    with open(args.file, encoding="utf-8") as f:
        words = f.read().strip()
    if not words:
        sys.exit(f"Refused: {args.file} holds no words.")
    told = instructions() if command == "codex" else []
    r = subprocess.run(locked([*run, *before, *told, words, *after]), cwd=ROOT, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode:
        sys.exit(f"{name} stopped, exit {r.returncode}: {r.stderr.strip()[-600:]}")


if __name__ == "__main__":
    main()
