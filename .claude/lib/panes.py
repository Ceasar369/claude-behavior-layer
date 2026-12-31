#!/usr/bin/env python3
"""panes.py — opening an iTerm pane, typing into one, and finding a session's: the one home of its AppleScript."""

import collections
import contextlib
import io
import json
import os
import re
import shlex
import subprocess
import sys
import threading
import time
import traceback

import accounts
import ais
import night
import ports
import reader
import registry
import sendnow
import transcripts
import typist
import waves
import yes

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# `right` and `down` split the anchor, `tab` joins its window, `window` ignores it.
WHERE = ("right", "down", "tab", "window")

# The efforts `claude --effort` accepts. A model is any name `--model` takes.
EFFORTS = ("low", "medium", "high", "xhigh", "max")

# The account a session runs under is its config folder, and nothing else
# can set it once the process is up, so the folder is named on the line
# itself. Claude Code's own folder names none, so the boot line first
# drops any it inherited.
def named(folder: str) -> str:
    """CLAUDE_CONFIG_DIR as a boot line sets it, empty for Claude Code's own folder."""
    if folder == accounts.DEFAULT:
        return ""
    home = os.path.expanduser("~") + os.sep
    at = "$HOME/" + shlex.quote(folder[len(home):]) if folder.startswith(home) else shlex.quote(folder)
    return f"CLAUDE_CONFIG_DIR={at} "


# Each account's, as a boot line starts with it: lib/accounts.py's.
CONFIG = {a: named(accounts.ACCOUNTS[a]["folder"]) for a in accounts.KNOWN}

# Every process a Claude session starts carries its markers: CLAUDECODE,
# CLAUDE_CODE_CHILD_SESSION, its CLAUDE_CONFIG_DIR, its session id. A
# claude started under them is a child session, and saves no transcript.
# An app a call brings up keeps that call's environment, so every call to
# iTerm goes out without them, and every boot line drops them first.
UNSET = "unset -m 'CLAUDE*'; "

# Set after UNSET, on a Haiku session's claude line alone.
HAIKU_SUBAGENTS = "CLAUDE_CODE_SUBAGENT_MODEL=haiku CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1 "


def clean() -> dict:
    """This process's environment, with no Claude session's markers in it."""
    return {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}

WINDOW = '''tell application "iTerm"
  set wn to (create window with default profile)
  set n to current session of current tab of wn
  return id of n
end tell'''

# Text and return are two writes, a second apart. Sent together they
# arrive as one paste, and a return inside a paste is a newline, not a
# send. The line then sits in the prompt, typed and unsent.
#
# Each write is its own script, and write() retries it. A script searches
# for the pane anew, because a pane reached through windows by position
# breaks when a window changes place, as one going full screen does.
#
# The text itself goes in pieces, because a long enough line outruns the
# prompt and it keeps only what arrived last.
#
# 400 is measured, at a Claude prompt and at a shell: it arrived whole.
# Smaller pieces lose no less, and a message still arriving is one I can
# type into by mistake.
#
# Bracketed paste is not the answer. Claude Code recognises it, draws
# "[Pasted text #N]", and treats it as pasted content rather than as my
# own words. A message is meant to arrive as my typing.
#
# The pane is found first, and typed into once the walk is over. The walk
# follows the layout, and a split elsewhere renumbers it while it runs.
# The pane is held by its id, so it still
# answers after a split. `contents of` would not do: on a session it is
# the text on screen, not the session.
WRITE = '''tell application "iTerm"
  set s to missing value
  repeat with w in windows
    repeat with t in tabs of w
      repeat with c in sessions of t
        if (id of c) is "{pane}" then set s to (session id "{pane}" of t)
      end repeat
    end repeat
  end repeat
  if s is missing value then return ""
{writes}  return "1"
end tell'''

PIECE = 400
PAUSE = 0.15

# A window going full screen, or coming back, makes iTerm refuse every
# search of its windows for about 0.4 seconds. Measured on iTerm 3.7.6: 8
# of 170 searches failed, in three stretches, across one round trip. A
# failed search types nothing, so it is tried again, a second apart.
TRIES = 3
A_RETRY = 1

# Told of each refused write, with iTerm's words. lib/launch.py sets it to
# its log. One holder of the hook, since panes cannot import launch.
MISSED = [lambda pane, why: None]

# A new pane answers with its id before its shell has drawn a prompt, and
# a line typed into that gap lands scrambled. Half a second, measured, lands it whole.
SETTLE = 0.5

RETURN = "          tell s to write text (character id 13) newline NO\n"
A_RETURN = 1

# Control-K then Control-U, ten times, in one write: a Claude prompt
# emptied before a command types. Each pair kills one line, the cursor
# anywhere on it, and the next pair the break above. Stray letters left in
# the box would join the front of the command, and it would never run.
WIPE = ("          tell s to write text ("
        + " & ".join(["(character id 11)", "(character id 21)"] * 10)
        + ") newline NO\n"
        f"          delay {PAUSE}\n")

# Control-U, which kills the line the cursor sits on. A new pane is not
# always at an empty prompt: a recalled command can be sitting there, and
# the next thing typed joins onto the end of it. Killing the line costs
# nothing when the line is already empty.
CLEAR = "          tell s to write text (character id 21) newline NO\n"

# Every pane's id, then the terminal it holds. A browser pane holds none,
# and its tty reads "missing value".
LIST = '''tell application "iTerm"
  set out to ""
  repeat with w in windows
    repeat with t in tabs of w
      repeat with s in sessions of t
        set out to out & (id of s) & " " & (tty of s) & linefeed
      end repeat
    end repeat
  end repeat
  return out
end tell'''


# At most ASKERS programs ask iTerm at once, from one process: osascript
# here, and lib/iterm.py's tool. Uncapped, a slow iTerm piles up hundreds
# waiting at once, filling the Mac's memory. An ask that finds no place
# within its own timeout is never started.
ASKERS = threading.BoundedSemaphore(3)

# More than BURST asks inside BURST_SECONDS is a flood. One line on stderr,
# 1100's server log, names its askers, at most once a minute.
BURST, BURST_SECONDS = 50, 10
ASKS: collections.deque = collections.deque()
TOLD = [0.0]
TALLY = threading.Lock()


def asker() -> str:
    """Who asks iTerm: the first caller outside this module and lib/iterm.py."""
    for f in reversed(traceback.extract_stack()[:-2]):
        if os.path.basename(f.filename) not in ("panes.py", "iterm.py"):
            return f"{os.path.basename(f.filename)}:{f.lineno} {f.name}"
    return "unknown"


def tally() -> None:
    """Count one ask, and name the askers once they flood. Never raises."""
    try:
        now, who = time.time(), asker()
        with TALLY:
            ASKS.append((now, who))
            while now - ASKS[0][0] > BURST_SECONDS:
                ASKS.popleft()
            if len(ASKS) <= BURST or now - TOLD[0] < 60:
                return
            TOLD[0], count = now, len(ASKS)
            top = collections.Counter(w for _, w in ASKS).most_common(5)
    except Exception:
        return
    print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} panes: {count} iTerm asks in {BURST_SECONDS} seconds, from "
          + ", ".join(f"{w} ({n})" for w, n in top), file=sys.stderr, flush=True)


def ask(argv: list, timeout: float) -> subprocess.CompletedProcess:
    """One program asking iTerm once a place among ASKERS frees, else subprocess.TimeoutExpired."""
    tally()
    if not ASKERS.acquire(timeout=timeout):
        raise subprocess.TimeoutExpired(argv, timeout)
    try:
        return subprocess.run(argv, env=clean(), capture_output=True, text=True, timeout=timeout)
    finally:
        ASKERS.release()


def run(script: str, timeout: float = 10) -> str | None:
    """One osascript call. None means the question was not answered."""
    try:
        r = ask(["/usr/bin/osascript", "-e", script], timeout)
    except Exception:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def write(pane: str, writes: str) -> bool:
    """One write into a pane, tried up to TRIES times until iTerm finds the pane."""
    script = WRITE.format(pane=pane, writes=writes)
    for i in range(TRIES):
        if i:
            time.sleep(A_RETRY)
        try:
            r = ask(["/usr/bin/osascript", "-e", script], 20)
        except subprocess.TimeoutExpired:
            MISSED[0](pane, "timed out")
            return False  # it may still land, so it is never tried again
        except Exception as e:
            MISSED[0](pane, str(e))
            continue
        if r.returncode == 0 and r.stdout.strip() == "1":
            return True
        MISSED[0](pane, r.stderr.strip() or "pane not found")
    return False


def detach(script: str) -> None:
    """The same call, abandoned. For a line that must land after this exits."""
    try:
        subprocess.Popen(["/usr/bin/osascript", "-e", script], env=clean(),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    except Exception:
        return


def me() -> str:
    """This session's own pane: the one holding its terminal now."""
    # A hook or a tool call sits on no terminal, so the session's own process is asked.
    # A background session inherits its ITERM_SESSION_ID from the pane it left, another session's.
    if bg := background(int(os.environ.get("CLAUDE_PID") or 0)):
        return attached(bg)
    tty = tty_of(os.environ.get("CLAUDE_PID") or os.getpid())
    for _ in range(3):  # a list read during a split can miss this pane
        found = on(tty)
        if found is None:
            # The shell's starting id can outlive its pane: only when iTerm cannot be asked.
            return os.environ.get("ITERM_SESSION_ID", "").split(":", 1)[-1]
        if found or not tty:
            return found
        time.sleep(1)
    caller = int(os.environ.get("CLAUDE_PID") or 0)
    mine = next((r for r in registry.entries().values() if caller and registry.pid_of(r) == caller), None)
    return parked(mine) if mine else ""


def parked(record: dict, within: float = 0) -> str:
    """The pane an older process of a session still holds, "" when none."""
    # A session sent to the background runs on in no pane; the process it left holds the pane I see.
    try:
        # open() is this module's own, below, so the file comes through io.
        with io.open(os.path.join(registry.folder(record["number"]), registry.RECORD)) as f:
            first = json.load(f)
    except (KeyError, OSError, ValueError):
        return ""
    running = registry.claude_records()
    for sid, _ in registry.chain(first):
        found = on(tty_of(running[sid]["pid"]), within) if sid in running else ""
        if found:
            return found
    return ""


# Claude Code runs a background session in its daemon, on a terminal no pane holds. `claude attach`
# shows it in a pane, and types what that pane is typed: the only pane it has.
def background(pid: int) -> dict:
    """Claude Code's record of the background session running as PID, else {}."""
    return next((r for r in registry.claude_records().values()
                 if pid and r.get("kind") == "bg" and int(r.get("pid") or 0) == pid), {})


def attached(bg: dict, within: float = 0) -> str:
    """The pane where `claude attach` shows background session BG, "" when none."""
    names = {bg.get("jobId"), bg.get("sessionId")} - {None, ""}
    seen = ports.PROCESSES.last() if within and ports.PROCESSES.running() else ports.everything()
    ttys = {f"/dev/{t}" for _, _, t, cmd in seen.values()
            if t != "??" and (a := cmd.split())[:1] and os.path.basename(a[0]) == "claude"
            and a[1:2] == ["attach"] and a[2:3] and a[2] in names}
    return next((p for p, t in (terminals(within) or {}).items() if t in ttys), "")


def attach(bg: dict, acct: str) -> str:
    """A new window showing background session BG through `claude attach`, its pane once it shows, else ""."""
    if str(acct) not in CONFIG or not re.fullmatch(r"[A-Za-z0-9-]+", bg.get("jobId") or ""):
        return ""
    new = open("window")
    if not new or not say(new, f"{UNSET}cd {ROOT} && {CONFIG[str(acct)]}claude attach {bg['jobId']}", by=""):
        return ""
    for _ in range(ATTACH_WAIT):
        time.sleep(1)
        if attached(bg) == new:
            time.sleep(SETTLE * 4)  # its screen draws after its process starts: a line typed sooner is lost
            return new
    return ""


# Seconds a new `claude attach` gets to start before its pane counts as not made.
ATTACH_WAIT = 15


def pane(record: dict, pid: int | None = None, within: float = 0) -> str:
    """A registered session's pane: the iTerm pane holding its terminal now."""
    saved = record.get("pane", "")
    pid = registry.pid_of(record) if pid is None else pid
    if bg := background(pid):
        found = attached(bg, within)
        if found != saved and record.get("number"):
            registry.repane(record["number"], found)
        return found
    found = on(tty_of(pid), within) if pid else None
    if found is None:
        # A restart or a resume leaves the record's pane behind: it stands in only here.
        return saved
    if pid and not found:
        return parked(record, within)
    # Kept, so once the process ends the record tells closed from gone.
    if found and found != saved and record.get("number"):
        registry.repane(record["number"], found)
    return found


def pane_of(number: str) -> str:
    """A registered session's pane, by its two-digit number. pane() answers it."""
    s = str(number)
    if not s.isdigit():
        return ""
    record = registry.entries().get(f"{int(s):02d}")
    return pane(record) if record else ""


def numbers(within: float = 0) -> dict:
    """Every running session's number, by the pane it sits in now, iTerm asked once at most."""
    held, running = registry.entries(), registry.claude_records()
    terminals(within)
    found = {}
    for number, record in held.items():
        pid = registry.pid_of(record, running)
        at = pane(record, pid, within or FRESH) if pid else ""
        if at:
            found[at] = number
    return found


def anchor(frm=None) -> str:
    """The pane a placement hangs off. A number, an id, or mine."""
    if frm in (None, ""):
        return me()
    s = str(frm)
    return pane_of(s) if re.fullmatch(r"\d{1,2}", s) else s


# Every session's terminal, as last listed, and when. A page asks for each
# session's in turn: all of them within one second read one ps call, for
# every running session's pid at once.
TTYS: list = [0.0, {}]
A_SECOND = 1.0


def tty_of(pid) -> str:
    """The terminal a process sits on, as iTerm names it, or empty when none."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return ""
    if pid <= 0:
        return ""
    # Inside 1100, the process list read in the background names it, and no
    # program starts. A process too new for that list is asked of ps.
    if ports.PROCESSES.running() and pid in (seen := ports.PROCESSES.last()):
        t = seen[pid][2]
        return f"/dev/{t}" if t and t != "??" else ""
    if pid not in TTYS[1] or time.time() - TTYS[0] >= A_SECOND:
        wanted = {pid} | {int(d["pid"]) for d in registry.claude_records().values()}
        found = {p: "" for p in wanted}
        for line in subprocess.run(["/bin/ps", "-o", "pid=,tty=", "-p", ",".join(str(p) for p in sorted(wanted))],
                                   capture_output=True, text=True).stdout.splitlines():
            p, _, t = line.strip().partition(" ")
            t = t.strip()
            if p.isdigit():
                found[int(p)] = f"/dev/{t}" if t and t != "??" else ""
        TTYS[:] = [time.time(), found]
    return TTYS[1].get(pid, "")


# A page takes an answer from iTerm this many seconds old. iTerm takes a
# fifth of a second to answer, and a page draws on every beat it hears.
# 1100 rechecks every 3 seconds, so a fresher answer would go unread.
FRESH = 3

# terminals()'s last answer, and when it was given; when a page last asked
# for one; and whether a refresher runs. 1100 runs one, freshen(): while
# pages keep asking, it asks iTerm every FRESH seconds on a thread of its
# own, and a page takes the last answer at once, never waiting on iTerm. A
# tool run alone has none, and asks iTerm itself.
LAST = [0.0, None]
ASKED = [0.0]
REFRESHING = [False]
# How long after a page's last ask the refresher keeps asking iTerm.
WANTED = 60


def terminals(within: float = 0) -> dict | None:
    """Every open pane's id, mapped to its terminal or "", or None when iTerm is not running."""
    if within:  # only a page drawing itself passes it: whatever acts on a pane asks afresh
        ASKED[0] = time.time()
        # With the refresher on, any age serves, so a stalled iTerm never holds a draw up.
        if (REFRESHING[0] and LAST[0]) or time.time() - LAST[0] < within:
            return LAST[1]
    # pgrep skips the processes that started it unless -a is passed, and
    # iTerm2 started every process in a pane: a session, its hooks, its tools.
    if subprocess.run(["/usr/bin/pgrep", "-a", "-x", "iTerm2"],
                      capture_output=True).returncode != 0:
        found = None
    else:
        out = run(LIST, within or 10)
        found = None if out is None else {
            p: t if t.startswith("/dev/") else ""
            for p, _, t in (line.partition(" ") for line in out.splitlines()) if p}
    # A pane opened or closed since the last answer is told at once: lib/reader.py's moved().
    news = bool(LAST[0]) and found != LAST[1]
    LAST[:] = [time.time(), found]
    if news:
        reader.moved()
    return found


def freshen(every: float = FRESH) -> None:
    """The refresher, on its own thread while 1100 runs: asks iTerm every `every` seconds while pages ask."""
    REFRESHING[0] = True
    while True:
        if not LAST[0] or time.time() - ASKED[0] < WANTED:
            try:
                terminals()
            except Exception:
                pass
        time.sleep(every)


def ids(within: float = 0) -> set | None:
    """Every pane id open now, or None when iTerm cannot answer, so none is called missing on a guess."""
    found = terminals(within)
    return None if found is None else set(found)


def on(tty: str, within: float = 0) -> str | None:
    """The pane holding a terminal, "" when none does, None when iTerm is not running."""
    found = terminals(within)
    if found is None:
        return None
    return next((p for p, t in found.items() if tty and t == tty), "")


# The door a line one session types into another meets, before it types:
# tools/panes.py's say. talking.md: an open wave gets its answer on the
# wave.
# 1100's buttons, a hook and a launch type past it.
CLARIFY = "python3 .claude/tools/clarify-page.py"

# What Send types, and a stop: they pass the wave.
PASSING = ("/9-stop", "/clarify-items")

# A sentence of mine asking the send itself.
SENDING = r"\b(?:send|message|launch|type)\b"
# "tell" asks it only before its reader, never as "tell me" or "can't tell it".
TELLING = (r"(?<!can )(?<!cannot )(?<!not )(?<!n['’]t )(?<!never )(?<!had to )(?<!do I )(?<!should I )(?<!help me )"
           r"(?<![\"“])\btell\s+(?:(?:it|them|both)\b(?!\s+apart)"
           r"|(?:(?!(?:me|us|you|which|whether|if|what|how|when|why|where|who)\b)[\w'’]+\s+){0,2}"
           r"(?:sessions?|advisor|lead|driver|thinker|writer)\b)")
SEND_WORDS = re.compile(f"{SENDING}|{TELLING}", re.I)


def flat(text: str) -> str:
    return " ".join(text.split())


def names(sentence: str, nn: str, title: str) -> bool:
    """Whether a sentence names session NN: "session 7", "sessions 05 and 07", or its title."""
    return bool(re.search(rf"\bsessions?\b[^.!?\n]*?\b0?{int(nn)}\b", sentence, re.I)
                or (title and title in sentence))


def mine_in(nn: str, held: dict, until: str = "") -> list:
    """My own lines in session NN's transcript tail, up to the stamp UNTIL, as (words, stamp, yes.py's meant()), oldest first."""
    kept = typist.into(nn)

    def lines(records: list) -> list:
        # Run at each reading back, and typer() uses an entry up: each run takes its own copy.
        out, left = [], list(kept)
        for d, meant in yes.each(records):
            text, at = transcripts.mine(d), transcripts.stamp(d)
            if not typist.typer(left, text, at) and not (until and at > until):
                out.append((text, at, meant))
        return out

    return lines(transcripts.back(transcripts.of(held.get(nn)), lines))


def door(nn: str, line: str, me: str, until: str = "") -> str:
    """Why session ME may not type LINE into session NN, or "" when it may, by my words up to the stamp UNTIL."""
    if not me or not nn or me == nn:
        return ""
    held = registry.entries()
    words, _, meant = (mine_in(me, held, until) or [("", "", "")])[-1]
    said = flat(line)
    wave, _, head, _ = waves.newest(nn)
    # A line I dictated, my words asking the send, my yes to your Ruling asking it, Send's line and a stop all pass.
    # So does my goodnight, passed on while my night runs.
    if len(said.split()) >= 3 and said in flat(words) or SEND_WORDS.search(meant) or said.startswith(PASSING) \
            or said == flat(waves.typed(head)) or night.says(line) and night.goodnight():
        return ""
    if wave and not head.get("sent") and not head.get("closed"):
        return (f"Refused: session {nn}'s wave {wave} waits on my page. Nothing was typed. "
                f"Put each verdict under its item: `{CLARIFY} propose {nn} --item N --agree|--feedback --by {me}`. "
                f"Put the rest as its side note: `{CLARIFY} propose {nn} --note --by {me}`, its words on stdin. "
                f"Words changing what its items rest on answer the wave whole: add `--whole`.")
    return ""


# What makes the words around an ask no ask: a no, a question about it, or a time it waits for.
NO_ASK = re.compile(r"n['’]t\b|\b(?:not|never|no|without|did|why|whether|how|who|before|until|when|once|after|if"
                    r"|should (?:we|I|you|it))\b", re.I)
# A sentence of mine opening something, and what stands before its tab or its window.
OPENS = re.compile(r"\b(?:open|launch|start|boot|put|place|clone|run|move)\b", re.I)
KIND = r"(?:an?|one|another|its|their|the)\s+(?:(?:new|own|separate|different|second|other)\s+){0,2}"
ELSEWHERE = ("Refused: no newest words of mine ask a {0}. Nothing opened. "
             "A session opens below its launcher: leave --where out.")


def elsewhere(where: str) -> str:
    """Why this caller may not open a pane as WHERE, or "": a session takes a tab or a window on my newest words alone."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    # My own shell sits in no session.
    if where not in ("tab", "window") or not (sid or os.environ.get("CLAUDE_PID")):
        return ""
    held = registry.entries()
    nn = registry.number_of(sid, held) or numbers().get(me(), "")
    asks = re.compile(rf"\b(?:in|into|as|(?:open|give)(?: me| it)?)\s+{KIND}{where}\b", re.I)
    for said in re.split(r"(?<=[.!?])\s+|\n+", (yes.latest((held.get(nn) or {}).get("transcript", "")) or ("", ""))[1]):
        for hit in asks.finditer(said):
            # "In a new tab, launch it" asks one. "What else opens as a tab", an opening named later, asks none.
            before = said[:hit.start()]
            if OPENS.search(said if not before.strip() else said[:hit.end()]) \
                    and not re.search(r"\bnothing\b", before, re.I) and not NO_ASK.search(re.split(r"[,;:]", before)[-1]):
                return ""
    return ELSEWHERE.format(where)


# Set on a thread while a press of mine types: pressed().
PRESSING = threading.local()


@contextlib.contextmanager
def pressed():
    """Each line say() types inside it is mine, kept as a press: a button on 1100. Words I wrote in a box say by=""."""
    was = getattr(PRESSING, "on", False)
    PRESSING.on = True
    try:
        yield
    finally:
        PRESSING.on = was


# What opens a skill's line typed to an AI holding no slash command.
SKILL = "Run the skill "


def spoken(line: str, nn: str) -> str:
    """LINE as session NN's own AI takes it."""
    # Codex drops a slash command it does not hold, so a skill's line asks for it in words there.
    m = re.match(r"/([a-z0-9-]+)(?:\s+(.*))?$", line, re.S)
    if not m or ais.company(registry.entries().get(nn)) not in ("codex", "gemini") \
            or not os.path.isfile(os.path.join(ROOT, ".claude", "skills", m[1], "SKILL.md")):
        return line
    return f"{SKILL}{m[1]}" + (f", with these words: {m[2]}" if m[2] else ".")


def say(pane: str, line: str, delay: float = 0, enter: bool = True,
        clear: bool = False, by: str | None = None, to: str = "") -> bool:
    """Type one line into a pane, return pressed unless `enter` is off; False when any part never landed."""
    if not pane:
        return False
    line = spoken(line, to or typist.reader(pane))
    button = by is None and getattr(PRESSING, "on", False)
    if by is None:
        by = "" if button else typist.TOOL
    # Every typed line passes here, so here its typer is kept. A line left unsent is mine: I send it.
    if (by or button) and enter and (nn := to or typist.reader(pane)):
        typist.note(nn, line, by)
    pieces = [line[i:i + PIECE] for i in range(0, len(line), PIECE)] or [""]
    # Only Hand over and clarify's Send clear: I may have added to what another button typed.
    steps = ([WIPE] if clear else []) + [
        f'          tell s to write text "{p}" newline NO\n'
        f"          delay {PAUSE}\n"
        for p in (q.replace("\\", "\\\\").replace('"', '\\"') for q in pieces)]
    if delay:  # a hook typing into its own pane, while its prompt is still being submitted
        tail = f"          delay {A_RETURN}\n{RETURN}" if enter else ""
        detach(f"delay {delay}\n" + WRITE.format(pane=pane, writes="".join(steps) + tail))
        return True
    if not all(write(pane, step) for step in steps):
        return False
    if not enter:
        return True
    time.sleep(A_RETURN)
    if not write(pane, RETURN):
        return False
    try:
        sendnow.after(pane, line)  # a working session queues the line: send it past a running call
    except Exception:
        traceback.print_exc()  # the line is sent: its key alone is lost
    return True


# The keys a page presses, each as the bytes my keyboard sends for it.
# send-now is Claude Code's Ctrl+X Ctrl+S.
KEYS = {"escape": "(character id 27)", "shift-tab": '((character id 27) & "[Z")',
        "send-now": "((character id 24) & (character id 19))", "down": '((character id 27) & "[B")', "tab": "(character id 9)"}


def press(pane: str, *keys: str) -> bool:
    """Press keys in a pane, in order, as I would."""
    if not pane or not keys:
        return False
    writes = "".join(f"          tell s to write text {KEYS[k]} newline NO\n          delay {PAUSE}\n"
                     for k in keys)
    return run(WRITE.format(pane=pane, writes=writes)) == "1"


def open(where: str = "down", frm=None, cwd: str = "") -> str:
    """Make a pane and return its id, settled and empty, or "" when it was not made."""
    if where not in WHERE:
        return ""
    if where == "window":
        new = run(WINDOW) or ""
    else:
        import iterm  # noqa: PLC0415  it imports panes
        at = anchor(frm)
        if not at:
            return ""
        # Never by AppleScript: a split iTerm refuses hangs there, and says nothing.
        new = (iterm.tab(iterm.window_of(at)) if where == "tab" else iterm.split(at, where))[0]
    if not new:
        return ""
    settle(new)
    if cwd:
        say(new, f"cd {cwd}")
    return new


def settle(pane: str) -> None:
    """Wait for a new pane's shell, then empty its prompt. Every new pane needs both."""
    time.sleep(SETTLE)
    write(pane, CLEAR)


def programs(pane: str) -> list | None:
    """What runs in a pane apart from its login and its shell, or None when iTerm did not answer."""
    found = terminals()
    if found is None:
        return None
    tty = found.get(pane, "")
    if not tty:
        return []
    out = subprocess.run(["/bin/ps", "-t", tty.removeprefix("/dev/"), "-o", "command="],
                         capture_output=True, text=True).stdout
    return [c for c in out.splitlines() if not c.startswith("/usr/bin/login")
            and c.split()[:1] != ["-zsh"]]


def boot_line(words: str = "", acct: str = "1", model: str = "", effort: str = "",
              number: str = "", fork: str = "", chrome: str = "") -> str:
    """The line that starts a numbered session, or empty when a value is refused. CHROME is one server's JSON."""
    if effort and effort not in EFFORTS:
        return ""
    if model and not re.fullmatch(r"[A-Za-z0-9.-]+", model):
        return ""
    if fork and not re.fullmatch(r"[A-Za-z0-9-]+", fork):
        return ""
    if str(acct) not in CONFIG:
        return ""
    clean = re.sub(r"[^A-Za-z0-9 -]", "", words).strip()
    asked = f"{int(number):02d} " if str(number).isdigit() else ""
    # /0-session blocks its prompt, so the launch costs no model turn.
    prompt = f"/0-session {asked}{clean}".strip()
    # A fork's transcript must already sit in this account's folder: lib/launch.py's carry().
    tuned = (f" --model {model}" if model else "") + \
        (f" --effort {effort}" if effort else "") + \
        (f" --resume {fork} --fork-session" if fork else "") + \
        (f" --mcp-config {shlex.quote(chrome)}" if chrome else "")
    forced = HAIKU_SUBAGENTS if "haiku" in model else ""
    # From ROOT always: settings.json reaches each hook through $CLAUDE_PROJECT_DIR, the folder started in.
    return f'{UNSET}cd {ROOT} && {CONFIG[str(acct)]}{forced}claude "{prompt}"{tuned}'


def boot(where: str = "down", frm=None, words: str = "", acct: str = "1",
         model: str = "", effort: str = "", number: str = "") -> str:
    """Make a pane and start a numbered session in it."""
    line = boot_line(words, acct, model, effort, number)
    if not line:
        return ""
    new = open(where, frm)
    if new:
        say(new, line)
    return new


def close(pane: str) -> bool:
    """Close a pane by exiting its shell."""
    return say(pane, "exit")  # AppleScript's own close leaves a window of several panes standing
