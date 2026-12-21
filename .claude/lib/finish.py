"""finish.py — how a session I drive finished, read one way for all who ask."""
# A driven session ends each turn one of: done, asking, waits, note, capped, error, full, blocked, gone.
# Every kind is read live from what Claude Code already writes, so no mark outlives what it marked.
# A wait's timeout is never a finish. Only what the session shows is.

import datetime
import json
import os
import re
import subprocess
import tempfile
import time
import zoneinfo

import accounts
import drive
import fence
import hear
import models
import panes
import registry
import successor
import told
import transcripts
import wake

# A move proposing its own stop, handing its team lead its report, or
# waiting on its team lead to check it, as session-report sets, or on its
# driver to close it, as hooks/turn-reminder.py tells it: its work is
# reported done.
DONE = re.compile(r"^action: stop this session|/9-(?:session-)?stop|^action: .*tell session \d+ .*report\.md"
                  r"|^wait: session \d+, my team.s lead, checks|^wait\b.*\bcloses me\b", re.I)
# A move that waits. Naming a session, it finishes as waits, whatever the
# session left running. Naming nobody, with work it sent to the background
# still running, it is working: wake.waiting's. With none, its turn is
# over: it finishes as waits, once, then sits idle. One naming its own
# stop is done.
WAIT = re.compile(r"^wait\b", re.I)
# A line asking a question, whatever closes it.
QUESTION = re.compile(r"\?[\"'”’)*`]*\s*$", re.M)

# The words Claude Code ends a turn on once its context fills its window.
FULL = re.compile(r"^prompt is too long", re.I)

# Seconds past a reset before a capped session goes on. Claude Code's own
# resume waits 30 to 90, so the reset has surely landed by then.
AFTER = 30

# What a capped seat that drives or follows is typed at its reset, unless
# it is a team lead whose drive runs.
LIFTED = "Your cap lifted. Arm your wait again."

# Seconds after an API error before its one more try, so a busy server
# has time to clear.
RETRY = 60
# A failing step's tries, its first among them, as .claude/moments/thinking.md
# gives them: a turn's before its error reaches me, a launch row's too.
TRIES = 3

# Each account's two windows, as last kept.
STATE = os.path.join(registry.ROOT, ".claude", "state", "finish")
# Seconds between touches of a kept file whose windows have not moved.
SEEN = 60


def found(kind: str, at=None, reset: int = 0, move: str = "") -> dict:
    return {"kind": kind, "at": at, "reset": reset, "move": move}


def ending(said: str, move: str) -> str:
    """Which finish a turn's last words tell, from them whole and their move, as transcripts.last_said() gives both."""
    if DONE.search(move):
        return "done"
    if WAIT.search(move):
        return "waits"
    # With no move and no question, it asks nobody anything: a note on the way.
    return "asking" if transcripts.move(said) or wake.asks(move) or QUESTION.search(said) else "note"


def read(number: str, since: str = "") -> dict:
    """Session NN's finish, as {"kind", "at", "reset", "move"}."""
    # Gone and stopped carry no `at`, so every wait hears them.
    # Done, asking, waits and note count only a turn ending after `since`; every other kind holds whatever the bookmark.
    rec = registry.entries().get(number)
    if not rec:
        return found("stopped")
    live = registry.claude_records().get(rec.get("session_id"))
    if live is None:
        return found("gone")
    status = live.get("status")
    if status == "waiting":
        moved = live.get("statusUpdatedAt") or live.get("updatedAt") or 0
        return found("blocked", clock(moved / 1000))
    # Another company's AI ends no turn on a move its conversation marks. Idle, its report.md is its finish; with
    # none, its last words, kept by tools/outside-stop.py, ask.
    if rec.get("ai"):
        if status == "busy":
            return found("working")
        for kind, name in (("done", "report.md"), ("asking", registry.SAID)):
            path = os.path.join(registry.folder(number), name)
            if os.path.isfile(path):
                at = clock(os.path.getmtime(path))
                said = transcripts.last_kept(number)
                return found(kind, at, move=transcripts.move("\n".join(said[0][2])) if said else "") if at > since else found("idle")
        return found("idle")
    # Busy only on an agent it sent to the background, its turn is over.
    if status == "busy" and not wake.over(live, rec):
        return found("working")
    path = rec.get("transcript", "")
    # A closed turn's report, its Wait naming a session, or its ask of me is
    # told whatever the session left running: lib/told.py. A server left up
    # hid a report this way for 16 minutes.
    if (said := told.finish_of(path, since)) and told.reaches(said):
        return said
    if wake.waiting(live, rec):
        return found("working")
    tail = registry.tail(path)
    hit = failed(tail)
    if hit.get("error") == "invalid_request" and FULL.search(transcripts.texts(hit.get("message") or {})):
        return found("full", transcripts.stamp(hit))
    if hit.get("error") == "rate_limit":
        reset = reset_of(hit, rec.get("account", ""))
        lifted = clock(reset + AFTER) if reset and reset + AFTER <= time.time() else ""
        return found("capped", max(transcripts.stamp(hit), lifted), reset)
    if hit:
        when = transcripts.moment(hit)
        due_at = int(when.timestamp()) + RETRY if when and in_a_row(tail) < TRIES else 0
        tried = clock(due_at) if due_at and due_at <= time.time() else ""
        return found("error", max(transcripts.stamp(hit), tried), due_at,
                     transcripts.texts(hit.get("message") or {}).strip())
    said, at, move = transcripts.last_said(path)
    if said and transcripts.stamp(at) > since:
        return found(ending(said, move), transcripts.stamp(at), move=move)
    return found("idle")


def word(f: dict) -> str:
    """A finish as the states and the wait print it, with "due now" once its time has come."""
    now = ", due now" if f["reset"] and not due(f) else ""
    if f["kind"] == "capped" and f["reset"]:
        return f"capped until {drive.hour(f['reset'])}{now}"
    if f["kind"] == "error":
        return f"error, one more try at {drive.hour(f['reset'])}{now}" if f["reset"] else "error, three times in a row"
    return f["kind"]


def new(f: dict, since: str) -> bool:
    """Whether a wait bookmarked at `since` wakes on this finish."""
    return f["kind"] not in ("working", "idle") and (f["at"] is None or f["at"] > since)


def due(f: dict) -> float:
    """When a wait wakes by the clock, in epoch seconds; 0 when only a write can wake it."""
    go = (f["reset"] + AFTER if f["kind"] == "capped" and f["reset"]
          else f["reset"] if f["kind"] == "error" else 0)
    return go if go > time.time() else 0


def failed(tail: list) -> dict:
    """The API error a transcript ends on, or {} once anything was said after it."""
    # A meta record says nothing: a rename's reminder, or the line Claude Code types to resume a cap.
    for d in reversed(tail):
        if d.get("type") not in ("user", "assistant") or d.get("isMeta"):
            continue
        return d if d.get("isApiErrorMessage") else {}
    return {}


def cap(tail: list) -> dict:
    """The usage-limit error a transcript ends on, or {}."""
    hit = failed(tail)
    return hit if hit.get("error") == "rate_limit" else {}


def in_a_row(tail: list) -> int:
    """How many API errors, none a usage limit, a transcript ends on in a row."""
    # A turn that did any work between two errors breaks the row.
    n = 0
    for d in reversed(tail):
        if d.get("type") != "assistant" or d.get("isMeta"):
            continue
        if not d.get("isApiErrorMessage") or d.get("error") == "rate_limit":
            break
        n += 1
    return n


def reset_of(hit: dict, account: str) -> int:
    """When a cap lifts, in epoch seconds: its record's reset, else its window's; 0 when neither."""
    quota = hit.get("quotaLimits") or {}
    if isinstance(quota.get("resetsAt"), (int, float)):
        return int(quota["resetsAt"])
    window = limits(account).get(quota.get("rateLimitType") or "five_hour")
    return int(window.get("resets_at") or 0) if isinstance(window, dict) else 0


def clock(epoch: float) -> str:
    """An instant as a bookmark is written: this Mac's clock, to the second."""
    return time.strftime(transcripts.STAMP, time.localtime(epoch))


# ---- each account's windows ---------------------------------------------------

def keep(account: str, rate_limits, into: str = STATE) -> bool:
    """Keep one account's two windows, as the status line hands them over; True when it wrote."""
    # Written only when they moved, and whole at once, so a reader never sees half.
    # Unmoved, the file's time is touched instead, at most once a minute, so it says when last handed over.
    if account not in accounts.KNOWN or not isinstance(rate_limits, dict) or not rate_limits:
        return False
    path = os.path.join(into, f"limits-{account}.json")
    text = json.dumps(rate_limits, sort_keys=True) + "\n"
    try:
        with open(path) as f:
            if f.read() == text:
                if time.time() - os.path.getmtime(path) >= SEEN:
                    os.utime(path)
                return False
    except OSError:
        pass
    registry.write_whole(path, text)
    return True


def limits(account: str) -> dict:
    """One account's two windows, as last kept: five_hour and seven_day; {} when none were."""
    try:
        with open(os.path.join(STATE, f"limits-{account}.json")) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def past(account: str) -> bool:
    """Whether ACCOUNT sits past a window's limit, until that window's reset."""
    now = time.time()
    return any(isinstance(w, dict) and w.get("used_percentage", 0) >= 100 and w.get("resets_at", 0) > now
               for w in limits(account).values())


# ---- each account's windows, asked for --------------------------------------------

# Claude Code's /usage prints an account's two windows with no session
# open: a local command, never the model, so asking costs no usage. It runs
# from a folder of its own, outside the repo, loading no settings, so no
# hook fires, and it saves no session. It runs the claude a launch runs,
# lib/models.py's. It reads no stdin and holds no tool, so it can start
# nothing, and it carries lib/fence.py's mark.
ASK = ["-p", "/usage", "--setting-sources", "project", "--no-session-persistence", "--tools", ""]
ASKED_FROM = os.path.join(tempfile.gettempdir(), "usage-ask")
# Seconds between two asks of every account.
ASK_EVERY = 600
# "Current session: 4% used · resets Oct 9 at 6:10pm (America/New_York)",
# and the same for "Current week (all models)". A window not yet started
# names no reset.
USED = re.compile(r"^Current (session|week \(all models\)): (\d+(?:\.\d+)?)% used"
                  r"(?: · resets (\w{3}) (\d{1,2}) at (\d{1,2})(?::(\d{2}))?(am|pm) \(([^)]+)\))?", re.M)
NAMED = {"session": "five_hour", "week (all models)": "seven_day"}


def reset_at(month: str, day: str, hour: str, minute: str, half: str, zone: str, now: float) -> int:
    """A reset as /usage prints it, in epoch seconds."""
    # It names no year, so the year putting it nearest now is its own.
    try:
        tz = zoneinfo.ZoneInfo(zone)
    except (zoneinfo.ZoneInfoNotFoundError, ValueError):
        tz = None
    m = datetime.datetime.strptime(month, "%b").month
    h = int(hour) % 12 + (12 if half == "pm" else 0)
    year = datetime.datetime.fromtimestamp(now, tz).year
    at = [datetime.datetime(y, m, int(day), h, int(minute or 0), tzinfo=tz).timestamp() for y in (year - 1, year, year + 1)]
    return int(min(at, key=lambda t: abs(t - now)))


def read_usage(text: str, now: float) -> dict:
    """/usage's printout as the status line hands the windows over; {} unless the week reads."""
    out = {}
    for name, pct, *reset in USED.findall(text):
        used = float(pct)
        out[NAMED[name]] = {"used_percentage": int(used) if used.is_integer() else used,
                            "resets_at": reset_at(*reset, now) if reset[0] else 0}
    return out if "seven_day" in out else {}


def ask(account: str) -> dict:
    """Ask one account for its two windows, and keep them; {} when /usage could not be read."""
    if account not in accounts.KNOWN:
        return {}
    env = dict(os.environ)
    env.pop("CLAUDE_CONFIG_DIR", None)
    if (folder := accounts.ACCOUNTS[account]["folder"]) != accounts.DEFAULT:
        env["CLAUDE_CONFIG_DIR"] = folder
    os.makedirs(ASKED_FROM, exist_ok=True)
    try:
        r = subprocess.run([models.binary() or "claude", *ASK], cwd=ASKED_FROM, env=fence.marked(env),
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    got = read_usage(r.stdout, time.time())
    if got:
        keep(account, got)
    return got


def asking() -> None:
    """1100's asking, on its own thread: every account on start, then every ten minutes."""
    # An account whose windows a status line kept within ten minutes is not asked: each ask starts a whole claude.
    while True:
        for account in accounts.KNOWN:
            try:
                kept = os.path.getmtime(os.path.join(STATE, f"limits-{account}.json"))
            except OSError:
                kept = 0
            if time.time() - kept < ASK_EVERY:
                continue
            try:
                ask(account)
            except Exception:
                pass
        time.sleep(ASK_EVERY)


# ---- 1100's resume --------------------------------------------------------------

def driving() -> dict:
    """Every seat that drives, follows or launched a session it hears finish, with the reset of its last cap, or 0."""
    # A paused drive is left out, so nothing is ever typed into it.
    import follow  # named at the first ask, as this module's other readers of it do
    out, held = {}, registry.entries()
    for nn, rec in held.items():
        state = drive.state(nn)
        if state == "running" or state != "paused" and (
                successor.watching(nn, held) or any(follow.hears(nn, n, held) for n in follow.launches(nn))):
            hit = cap(registry.tail(rec.get("transcript", "")))
            out[nn] = reset_of(hit, rec.get("account", "")) if hit else 0
    return out


def line(nn: str) -> str:
    """What a capped seat is typed at its reset."""
    return drive.RESUME if drive.state(nn) == "running" else LIFTED


def resume(typed: set, now: float) -> dict:
    """Type line() into each seat driving() names whose cap's reset is past; returns the picture it acted on."""
    # Each reset is typed once, so a line the server refuses never repeats: Claude Code's own resume follows it.
    # A line iTerm never typed counts for nothing, and is tried again on the next pass.
    seen = driving()
    for nn, reset in seen.items():
        if reset and reset + AFTER <= now and (nn, reset) not in typed \
                and read(nn)["kind"] == "capped":
            if panes.say(panes.pane_of(nn), line(nn)):
                typed.add((nn, reset))
    return seen


def watch(hold: float = 900) -> None:
    """1100's resume, on its own thread, for as long as 1100 runs."""
    # A seat claimed or gone wakes it, so a new seat's folder is heard from then on.
    # `hold` is the safety net: the picture is read again after that long, heard or not.
    typed: set = set()
    while True:
        try:
            now = time.time()
            seen = resume(typed, now)
            ahead = [r + AFTER for r in seen.values() if r and r + AFTER > now]
            held = registry.entries()
            files = [registry.WORK] + [p for nn, rec in held.items() for p in (
                registry.folder(nn), drive.path(nn), rec.get("transcript", "") if nn in seen else "") if p]
            hear.until(lambda: driving() != seen or registry.entries().keys() != held.keys(), files,
                       seconds=min(ahead, default=now + hold) - now)
        except Exception:
            time.sleep(60)
