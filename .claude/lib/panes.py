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

# A pane id, and the window holding it. The search finishes before anything
# is created, because a split renumbers the sessions it is walking.
FIND = '''  set target to missing value
  set win to missing value
  repeat with w in windows
    repeat with t in tabs of w
      repeat with s in sessions of t
        if (id of s) is "{pane}" then
          set target to s
          set win to w
        end if
      end repeat
    end repeat
  end repeat
  if target is missing value then return ""
'''

# Each one leaves the new session in `n`. A profile clause taking a command
# returns missing value and opens nothing, so the command is typed instead.
MAKE = {
    "right": '''  tell target
    set n to (split vertically with same profile)
  end tell''',
    "down": '''  tell target
    set n to (split horizontally with same profile)
  end tell''',
    "tab": '''  tell win
    set tb to (create tab with default profile)
  end tell
  set n to current session of tb''',
}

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


def pane(record: dict, pid: int | None = None, within: float = 0) -> str:
    """A registered session's pane: the iTerm pane holding its terminal now."""
    saved = record.get("pane", "")
    pid = registry.pid_of(record) if pid is None else pid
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
# wave. thinking.md: a subject I hold with a session stays there, and my
# exact ruling is carried. 1100's buttons, a hook and a launch type past it.
CLARIFY = "python3 .claude/tools/clarify-page.py"

# What Send types, and a stop: they pass the wave and the ruling.
PASSING = ("/9-stop", "/clarify-items")

# A sentence of mine asking the send itself: never content to carry.
SEND_WORDS = re.compile(r"\b(?:send|message|launch|type)\b", re.I)


def flat(text: str) -> str:
    return " ".join(text.split())


def names(sentence: str, nn: str, title: str) -> bool:
    """Whether a sentence names session NN: "session 7", "sessions 05 and 07", or its title."""
    return bool(re.search(rf"\bsessions?\b[^.!?\n]*?\b0?{int(nn)}\b", sentence, re.I)
                or (title and title in sentence))


# A session called by number, alone or in a list: its numbers caught.
CALLED = re.compile(r"\bsessions?\s+(\d{1,2}(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+)\d{1,2}\b)*)(?!\d)", re.I)
# "you" beside the number: right before it, one word between at most, or right after it.
YOU_BEFORE = re.compile(r"\byou\w*[ ,(]+(?:\w+[ ,(]+)?$", re.I)
YOU_AFTER = re.compile(r"^[ ,)]+you\b", re.I)


def stranger(line: str, nn: str) -> str:
    """The first sentence of LINE calling its reader, session NN, by number with no "you" beside it, or ""."""
    # A code span and a quote name it as they found it.
    for sentence in re.split(r"(?<=[.!?])\s+", re.sub(r"`[^`]*`|\"[^\"]*\"|“[^”]*”", "…", line)):
        for m in CALLED.finditer(sentence):
            if int(nn) in map(int, re.findall(r"\d+", m.group(1))) \
                    and not YOU_BEFORE.search(sentence[:m.start()]) and not YOU_AFTER.match(sentence[m.end():]):
                return sentence
    return ""


# My sentence asking the sender to ask or tell the reader: what follows is what rides.
ASKING = re.compile(r"^(?:(?:please|and|then)\s+)*(?:ask|tell)\s+\x01\s+(?:(?:for|to|that|if|whether|about)\s+)?", re.I)
# The words that turn with "you", each with the form it takes.
TURNED = {"it": "you", "its": "your", "they": "you", "them": "you", "their": "your", "itself": "yourself",
          "is": "are", "was": "were", "has": "have", "does": "do", "goes": "go"}


def rides(sentence: str, said: str, nn: str, title: str) -> bool:
    """Whether SAID carries my sentence whole: word for word, or with "you" for session NN."""
    def called(m) -> str:
        every = re.findall(r"\d+", m.group(1))
        others = [n for n in every if int(n) != int(nn)]
        if len(others) == len(every):
            return m.group(0)
        return "\x01" + (f" and session{'s' * (len(others) > 1)} {' and '.join(others)}" if others else "")

    text = flat(sentence)
    if text in said:
        return True
    text = CALLED.sub(called, text.replace(title, "\x01") if title else text)
    text = ASKING.sub("", text).rstrip(".!?")
    words = []
    for word in text.split():
        core = re.match(r"^(\W*?)(\x01['’]s|[\w\x01'’-]+)(.*)$", word)
        if not core:
            words.append(re.escape(word))
            continue
        low, forms = core[2].lower(), [re.escape(core[2])]
        if low == "\x01":
            forms = [rf"you(?:,? \(?session 0?{int(nn)}\)?)?"]
        elif low.startswith("\x01"):
            forms = ["your", "you are", "you're", "you have"]
        elif low in TURNED:
            forms.append(TURNED[low])
        elif len(low) > 3 and low.endswith("s"):  # a verb turns: "finishes" to "finish"
            forms += [re.escape(core[2][:-1])] + [re.escape(core[2][:-2])] * low.endswith("es") \
                + [re.escape(core[2][:-3]) + "y"] * low.endswith("ies")
        words.append(f"{re.escape(core[1])}(?:{'|'.join(forms)}){re.escape(core[3])}")
    return bool(re.search(rf"(?<!\w){' '.join(words)}(?!\w)", said, re.I))


def mine_in(nn: str, held: dict) -> list:
    """My own lines in session NN's transcript tail, as (words, stamp, yes.py's meant()), oldest first."""
    kept = typist.into(nn)

    def lines(records: list) -> list:
        out = []
        for d, meant in yes.each(records):
            text, at = transcripts.mine(d), transcripts.stamp(d)
            if not typist.typer(kept, text, at):
                out.append((text, at, meant))
        return out

    return lines(transcripts.back((held.get(nn) or {}).get("transcript", ""), lines))


def door(nn: str, line: str, me: str, dropped: str = "") -> str:
    """Why session ME may not type LINE into session NN, or "" when it may."""
    if not me or not nn or me == nn:
        return ""
    import successor  # noqa: PLC0415  it imports panes, through its own imports
    held = registry.entries()
    words, at, meant = (mine_in(me, held) or [("", "", "")])[-1]
    said = flat(line)
    if (cold := stranger(said, nn)) and not said.startswith(PASSING):
        return (f"Refused: you type to session {nn}, and this sentence calls it by its number, as a stranger: "
                f"\"{cold}\" Nothing was typed. Write \"you\", or \"you, session {nn}\" when you name several. "
                f"My own sentence passes so too: \"I expect session {nn} to finish\" is typed \"I expect you to finish\".")
    if len(said.split()) >= 3 and said in flat(words):  # a line I dictated passes
        return ""
    # Only my own sentences ride whole; my yes to your Ruling asking the send asks it too.
    sentences = [s.strip() for part in words.splitlines() for s in re.split(r"(?<=[.!?])\s+", part) if s.strip()]
    asked = bool(SEND_WORDS.search(meant))
    wave, _, head, _ = waves.newest(nn)
    passing = said.startswith(PASSING) or said == flat(waves.typed(head))
    if wave and not head.get("sent") and not head.get("closed") and not passing and not asked:
        return (f"Refused: session {nn}'s wave {wave} waits on my page. Nothing was typed. "
                f"Put each verdict under its item: `{CLARIFY} propose {nn} --item N --agree|--feedback --by {me}`. "
                f"Put the rest as its side note: `{CLARIFY} propose {nn} --note --by {me}`, its words on stdin. "
                f"Words changing what its items rest on answer the wave whole: add `--whole`.")
    title = (held.get(nn) or {}).get("title", "")
    rules = [s for s in sentences if names(s, nn, title) and not SEND_WORDS.search(s)]
    since = time.strftime(transcripts.STAMP, time.localtime(time.time() - typist.WITHIN * 60))
    if not rules and not asked and any(t >= since for _, t, _ in mine_in(nn, held)) and successor.driven(nn, held) != me:
        return (f"Refused: I typed into session {nn} within {typist.WITHIN} minutes, and a subject "
                f"I hold there stays there. Nothing was typed. Hand me a draft instead: "
                f"\"Send to session {nn}.\", above a copy block.")
    # My sentences naming NN ride whole, calling it "you", unless ME typed into NN since, or DROPPED says why.
    if passing or dropped.strip() or any(e["by"] == me and e["at"] >= at for e in typist.into(nn)):
        return ""
    missing = [s for s in rules if not rides(s, said, nn, title)]
    if not missing:
        return ""
    return (f"Refused: my newest message to you rules session {nn}, and the line drops part of it. "
            f"Nothing was typed. Carry each sentence whole, \"you\" in session {nn}'s place, its verb turned with it:\n"
            + "".join(f"  {s}\n" for s in missing)
            + "Or pass --dropped \"<why>\", and show me why under Done.")


# Set on a thread while a press of mine types: pressed().
PRESSING = threading.local()


@contextlib.contextmanager
def pressed():
    """Each line say() types inside it is mine, kept nowhere: a press on 1100, or a send from my app."""
    was = getattr(PRESSING, "on", False)
    PRESSING.on = True
    try:
        yield
    finally:
        PRESSING.on = was


def spoken(line: str, nn: str) -> str:
    """LINE as session NN's own AI takes it."""
    # Codex drops a slash command it does not hold, so a skill's line asks for it in words there.
    m = re.match(r"/([a-z0-9-]+)(?:\s+(.*))?$", line, re.S)
    if not m or ais.company(registry.entries().get(nn)) not in ("codex", "gemini") \
            or not os.path.isfile(os.path.join(ROOT, ".claude", "skills", m[1], "SKILL.md")):
        return line
    return f"Run the skill {m[1]}" + (f", with these words: {m[2]}" if m[2] else ".")


def say(pane: str, line: str, delay: float = 0, enter: bool = True,
        clear: bool = False, by: str | None = None, to: str = "") -> bool:
    """Type one line into a pane, return pressed unless `enter` is off; False when any part never landed."""
    if not pane:
        return False
    line = spoken(line, to or typist.reader(pane))
    if by is None:
        by = "" if getattr(PRESSING, "on", False) else typist.TOOL
    # Every typed line passes here, so here its typer is kept. A line left unsent is mine: I send it.
    if by and enter and (nn := to or typist.reader(pane)):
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
        at = anchor(frm)
        if not at:
            return ""
        new = run('tell application "iTerm"\n' + FIND.format(pane=at)
                  + MAKE[where] + '\n  return id of n\nend tell') or ""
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
              number: str = "", fork: str = "") -> str:
    """The line that starts a numbered session, or empty when a value is refused."""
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
        (f" --resume {fork} --fork-session" if fork else "")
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
