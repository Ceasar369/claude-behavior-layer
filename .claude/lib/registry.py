#!/usr/bin/env python3
"""registry.py — the session registry: one folder per session, its record.json beside its work."""

import glob
import json
import os
import re
import shutil
import stat
import threading
import time

import accounts
import ais
import ports

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, ".claude", "state", "sessions")
# Only what cannot be read from outside the process; what a session does, Claude Code publishes live.
RECORD = "record.json"
WAVES = "waves"
# The prototype subject a session holds, one line. lib/prototypes.py keeps it.
PROTOTYPE = "prototype"
# What the session's status line last printed. tools/statusline.py keeps it.
STATUSLINE = "statusline"
# An outside AI's first message, as its launch wrote it, and the words each opens on. Never its work.
FIRST, OPENS = "first-message.md", "You are my session "
# What a Gemini last said of itself, for its status. Never its work.
STATE = "outside-state.json"
# An outside AI's last words, kept by tools/outside-stop.py as each turn ends: how it asks its lead. Never its work.
SAID = "last-words.md"

# A seat not claimed yet may hold its team's plan, put there by
# tools/drive.py's seat. This file says so, and names the seat
# whose drive put it: no claim, sweep or stop takes the plan away until
# the team takes it, and no launch picks the number unnamed.
PLANNED = "planned"

# A launch holds the number it picked, so no second launch picks it too.
# The marker sits in the number's folder until the claim empties it, and
# holds only while a claim may still come.
RESERVED = "reserved"
CLAIM = 90  # seconds a launched session has to claim its number

# A clarify wave. Kept for the session's life, and never its work.
WAVE = re.compile(r"wave-\d+\.md")

# A session's name is its number, then at most three words.
WORDS = 3

# CLAUDE_CONFIG_DIR picks the account, and a running session cannot change
# it. Nothing outside the process can read it, so it is recorded at claim
# time or nowhere. Each account is its folder, in this Mac's list:
# lib/accounts.py. The desktop app names no folder: its chats sit in
# Claude Code's own, whichever login it logged in with. It hands every
# process it starts that login's uuid instead, as CLAUDE_CODE_ACCOUNT_UUID.
ACCOUNTS = {accounts.ACCOUNTS[a]["folder"]: a for a in accounts.KNOWN}


def account() -> str:
    """The account this process runs under, or "?" for a folder the list lacks."""
    d = os.environ.get("CLAUDE_CONFIG_DIR", "")
    if d:
        return ACCOUNTS.get(os.path.abspath(os.path.expanduser(d)), "?")
    login = os.environ.get("CLAUDE_CODE_ACCOUNT_UUID", "")
    signed = accounts.logins().get(login) if login else None
    return signed[0] if signed else ACCOUNTS.get(accounts.DEFAULT, "?")


def kebab(text: str) -> str:
    """The words a session's name carries: lowercase, dashed, three at most, an apostrophe joining its word."""
    parts = re.findall(r"[A-Za-z0-9]+", re.sub(r"['’]", "", text.lower()))
    return "-".join(parts[:WORDS])


def folder(number: str) -> str:
    """One session's own folder. The path only, made or not."""
    return os.path.join(WORK, f"{int(number):02d}")


# What kept() last read of each file, beside the file's mark then.
KEPT: dict = {}

# While a thread draws one page, lib/wake.py's once(): each file it asked
# the disk about, as it stood then, and under None, entries()'s answer. A
# page asks about one file ten times over, and a file written during the
# draw is the next one's to show.
LOOK = threading.local()


def stood(path: str):
    """os.stat() of PATH, None while missing; inside one draw, the disk is asked once."""
    seen = getattr(LOOK, "seen", None)
    if seen is not None and path in seen:
        return seen[path]
    try:
        st = os.stat(path)
    except OSError:
        st = None
    if seen is not None:
        seen[path] = st
    return st


def words(path: str) -> str:
    """A file's whole text, for kept()."""
    with open(path, encoding="utf-8") as f:
        return f.read()


def kept(path: str, read):
    """What `read` answers of the file at PATH, read again only once it moved; None while missing."""
    # A page asks for every record and transcript link many times a second: reading each was half a draw.
    st = stood(path)
    if st is None:
        KEPT.pop((path, read), None)
        return None
    mark = (st.st_ino, st.st_size, st.st_mtime_ns)
    held = KEPT.get((path, read))
    if held is None or held[0] != mark:
        held = KEPT[(path, read)] = (mark, read(path))
    return held[1]


def loaded(path: str):
    """One record, as its file holds it, or None when it cannot be read."""
    try:
        with open(path) as f:
            got = json.load(f)
    except Exception:
        return None
    return got if isinstance(got, dict) else None


def entries() -> dict:
    """Every record on disk, by number, each on its session's current id."""
    seen = getattr(LOOK, "seen", None)
    if seen is None:
        return current()
    if None not in seen:
        seen[None] = current()
    return {nn: dict(record) for nn, record in seen[None].items()}


def current() -> dict:
    """entries(), read now."""
    # Sent to the background, a session runs on under a new id: the newest still running wins, else the chain's end.
    found = {}
    for name in sorted(listing(WORK)):
        if re.fullmatch(r"\d{2}", name) and (record := kept(os.path.join(WORK, name, RECORD), loaded)):
            found[name] = dict(record)
    live = None
    for number, record in found.items():
        links = chain(record)
        if len(links) > 1:
            live = claude_records() if live is None else live
            sid, path = next((c for c in reversed(links) if c[0] in live), links[-1])
            found[number] = {**record, "session_id": sid, "transcript": path}
    return found


# Claude Code writes this line at the head of its own record, never inside
# a message, so it opens a line of the transcript.
LINK = b'\n{"type":"continued-in"'


def continued_in(path: str) -> str:
    """The id a transcript's session went on under, or "" when it did not."""
    return kept(path, linked) or ""


def linked(path: str) -> str:
    """continued_in(), read from the transcript itself."""
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - TAIL))
            data = f.read()
    except OSError:
        return ""
    at = data.rfind(LINK)
    if at < 0:
        return ""
    end = data.find(b"\n", at + 1)
    try:
        d = json.loads(data[at + 1:end if end > 0 else None])
    except ValueError:
        return ""
    return d.get("continuedInSessionId") or ""


def chain(record: dict) -> list:
    """Every (id, transcript) a record's session has run under, oldest first."""
    sid, path = record.get("session_id", ""), record.get("transcript", "")
    links = [(sid, path)]
    while path:
        nxt = continued_in(path)
        if not nxt or any(nxt == s for s, _ in links):
            break
        path = os.path.join(os.path.dirname(path), f"{nxt}.jsonl")  # beside the one it continued from
        links.append((nxt, path))
    return links


def files(number: str) -> list:
    """Every work file in one session's folder, deepest last."""
    import launch  # launch imports this module, so it loads here
    import test_panes
    # A wave is no work: the session's own talk with me, kept for its life, gone with it.
    root = folder(number)
    waves = os.path.join(root, WAVES)
    kept = (RECORD, RESERVED, PROTOTYPE, STATUSLINE, FIRST, STATE, SAID, launch.NAMED, test_panes.FILE)
    found = []
    for base, _, names in os.walk(root):
        found += [os.path.join(base, n) for n in sorted(names)
                  if base != waves
                  and not (base == root and (n in kept or WAVE.fullmatch(n)))]
    return found


def planned(number: str) -> str:
    """The seat whose drive put a plan in this unclaimed seat's folder, or "" for none."""
    try:
        with open(os.path.join(folder(number), PLANNED)) as f:
            return f.read().strip()
    except OSError:
        return ""


def reserve(number: str) -> bool:
    """Hold a number for one launch; False when another launch holds it."""
    os.makedirs(folder(number), exist_ok=True)
    path = os.path.join(folder(number), RESERVED)
    try:  # O_EXCL, so two launches never both hold a fresh marker
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        if reserved(number):
            return False
        os.utime(path)
    return True


def reserved(number: str) -> bool:
    """Whether a launch holds this number now."""
    try:
        return time.time() - os.path.getmtime(os.path.join(folder(number), RESERVED)) < CLAIM
    except OSError:
        return False


def release(number: str) -> None:
    """Drop a failed launch's hold, and its folder when nothing else is there."""
    try:
        os.remove(os.path.join(folder(number), RESERVED))
        os.rmdir(folder(number))
    except OSError:
        pass


def work(number: str) -> list:
    """Every file in one session's folder that a person or a session made."""
    import launch
    import test_panes
    if planned(number):  # a plan waiting for its team is no work: a claim keeps it
        return []
    root = folder(number)
    kept = (RECORD, RESERVED, STATUSLINE, FIRST, STATE, SAID, launch.NAMED, test_panes.FILE)
    return [os.path.join(base, n) for base, _, names in os.walk(root) for n in sorted(names)
            if not (base == root and n in kept)]


def clear(number: str) -> int:
    """Empty one session's folder of what is not work, at its claim, and leave it standing; returns 0."""
    if work(number):
        raise RuntimeError(f"Session {number}'s folder holds work. Nothing was deleted.")
    if planned(number):
        return 0    # its team's plan stays, whole
    shutil.rmtree(folder(number), ignore_errors=True)
    os.makedirs(folder(number), exist_ok=True)
    return 0


def remove(number: str) -> str:
    """Delete one session's folder whole, its work too, at its stop; returns ""."""
    if planned(number):  # a plan waiting for its team stays: only the seat's own files go
        for name in (RECORD, RESERVED, STATUSLINE):
            try:
                os.remove(os.path.join(folder(number), name))
            except OSError:
                pass
        return ""
    driver = driver_of(number)
    if driver:  # a lead's looks pictures move to its driver, to stay on its Screenshots tab
        import drive  # drive imports this module, so it loads here
        base = os.path.join(folder(number), drive.REPORTS)
        for k in listing(base):
            looks = os.path.join(base, k, drive.LOOKS)
            if os.path.isdir(looks):
                to = os.path.join(folder(driver), drive.LOOKS, f"{int(number):02d}", k)
                os.makedirs(os.path.dirname(to), exist_ok=True)
                merge(looks, to)
    shutil.rmtree(folder(number), ignore_errors=True)
    return ""


# A driver's plan of teams, tools/teams.py's PLAN.
TEAMS = "teams.json"


def _grave(session_id: str) -> str:
    return os.path.join(ROOT, ".claude", "state", "9-session-stop", "ended", session_id)


def bury(session_id: str) -> None:
    """Marks a stopped session as ended for good, so no claim ever seats it again."""
    # Its /exit can wait behind a turn still running; a claim meanwhile would type /rename onto it.
    if session_id:
        os.makedirs(os.path.dirname(_grave(session_id)), exist_ok=True)
        open(_grave(session_id), "a").close()


def buried(session_id: str) -> bool:
    return bool(session_id) and os.path.exists(_grave(session_id))


def end(number: str, session_id: str) -> tuple:
    """The one way a seat ends: its ports, files, page and browser panes; returns (ports stopped, "")."""
    # They sit above this module, so they load here. The Claude process and pane are hooks/9-stop.py's.
    import iterm
    import launch
    import serve
    bury(session_id)
    if session_id:
        shots = os.path.join(ROOT, ".claude", "state", "playwright-mcp", session_id)
        if os.path.islink(shots):
            os.unlink(shots)
        else:
            shutil.rmtree(shots, ignore_errors=True)
    stopped = ports.sweep(number)
    aside = remove(number)
    serve.forget(number)
    for b in iterm.browsers():
        port = ports.of(b["url"])
        if (ports.in_scheme(port) and str(ports.plain(port))[2:] == number) \
                or launch.browser_number(number, b.get("name")):
            iterm.close(b["pane"])
    return stopped, aside


def driver_of(number: str) -> str:
    """The driver whose teams.json seats this session as a team's lead, or ""."""
    import drive  # drive imports this module, so it loads here
    import follow  # follow imports this module too
    seat = f"{int(number):02d}"
    rec = entries().get(seat)
    # Once a lead took its plan, only its own session counts: another on its seat is no team of the driver's.
    ours = lambda t: t.get("seat") == seat and (not t.get("session") or follow.same(t, rec, seat))
    for nn in listing(WORK):
        # A driver's record names its thinker; a thinker keeps a teams.json too, and leads no drive.
        if not re.fullmatch(r"\d{2}", nn) or nn == seat or not drive.record(nn).get("thinker"):
            continue
        try:
            with open(os.path.join(WORK, nn, TEAMS)) as f:
                got = json.load(f).get("teams")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(got, list) and any(isinstance(t, dict) and ours(t) for t in got):
            return nn
    return ""


def move(old: str, new: str) -> None:
    """Move one session's folder whole under its new number, its old record left for the claim to replace."""
    # A folder with no record has no owner, and nothing shows it or sweeps it.
    src, dst = folder(old), folder(new)
    os.makedirs(dst, exist_ok=True)
    for name in listing(src):
        if name != RECORD:
            merge(os.path.join(src, name), os.path.join(dst, name))
    shutil.rmtree(src, ignore_errors=True)


def merge(src: str, dst: str) -> None:
    """Move one path onto another: two folders merge, anything else replaces."""
    if os.path.isdir(src) and os.path.isdir(dst):
        for name in listing(src):
            merge(os.path.join(src, name), os.path.join(dst, name))
    else:
        os.replace(src, dst)


# Claude Code keeps one file per running session, carrying its id and its
# pid now, in its account's sessions folder. Every account's is read. Two
# that lead to the same files, as a link can make them, are read once.
LIVE = accounts.FOLDERS

# claude_records' last answer, and when it was read. A page draws every
# session, and every watched page draws each tick: all of them within one
# second read one process table.
PUBLISHED: list = [0.0, None]
A_SECOND = 1.0
# What that answer was read from: each record file's size and time, and
# inside 1100 the process list's read.
READ_FROM: list = [None]


def watched(numbers) -> list:
    """What a page hears for these sessions, so a change tells it at once."""
    out = [WORK]
    for n in numbers:
        own = folder(n)
        waves = os.path.join(own, WAVES)
        found = [(int(m.group(1)), os.path.join(waves, x)) for x in listing(waves)
                 if (m := re.fullmatch(r"wave-(\d+)\.md", x))]
        out += [own, os.path.join(own, RECORD), waves] + ([max(found)[1]] if found else [])
    # Every account's folder leads to the same files: each is heard once.
    seen = set()
    for folder_, files_ in published():
        for real in [folder_, *files_]:
            if real not in seen:
                seen.add(real)
                out.append(real)
    return out


def named(path: str) -> list:
    """listing(), read from the folder itself."""
    try:
        return os.listdir(path)
    except OSError:
        return []


def listing(path: str) -> list:
    """A folder's names, or none when it is missing, read again only once a name in it moved."""
    return list(kept(path, named) or ())


def records_in(live: str) -> tuple:
    """One sessions folder's real path, and each record file in it, as (real path, as named)."""
    return os.path.realpath(live), [(os.path.realpath(f), f) for f in glob.glob(os.path.join(live, "*.json"))]


def published() -> list:
    """Each account's sessions folder, then the outside AIs', with its record files, by real path."""
    out = []
    for live in [os.path.expanduser(f"{base}/sessions") for base in LIVE] + [ais.RUNS]:
        real, files_ = kept(live, records_in) or (os.path.realpath(live), [])
        out.append((real, dict(files_)))
    return out


def claude_records(fresh: bool = False) -> dict:
    """Claude Code's own record of every running session, by session id; `fresh` skips the kept answer."""
    # A press typing into a pane asks fresh, so a dialog that just opened is never typed into.
    def mark(f: str):
        if fresh and getattr(LOOK, "seen", None):
            LOOK.seen.pop(f, None)
        st = stood(f)
        return st and (st.st_size, st.st_mtime_ns)

    kept = not fresh and ports.PROCESSES.running()
    paths = {}
    for _, files_ in published():
        for real, f in files_.items():
            paths.setdefault(real, f)
    read_from = (ports.PROCESSES.at if kept else None, tuple(sorted((f, mark(f)) for f in paths)))
    if not fresh and PUBLISHED[1] is not None and READ_FROM[0] == read_from and (
            kept or time.time() - PUBLISHED[0] < A_SECOND):
        return PUBLISHED[1]
    READ_FROM[0] = read_from  # kept only while every record file holds, so a moved status is never read stale
    found = []
    for f in paths:
        try:
            with open(f) as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        if d.get("sessionId") and d.get("pid"):
            found.append(d)
    running = ports.started((d["pid"] for d in found), fresh)
    best = {}
    for d in found:
        began = running.get(int(d["pid"]))
        if began is None:
            continue
        if d.get("procStart") and " ".join(d["procStart"].split()) != began:
            continue  # a crash's leftover file, its pid handed to another process
        if d.get("updatedAt", 0) >= best.get(d["sessionId"], {}).get("updatedAt", -1):
            best[d["sessionId"]] = d
    PUBLISHED[:] = [time.time(), best]
    return best


# A transcript passes a megabyte in a long session, so only its tail is read.
TAIL = 200_000

# Each tail read, by path: its file's mark, its records, where each one's
# line starts, how far it was read, the bytes just before that, and what
# of_tail() read in it. A transcript only grows, so a grown one is read from
# there on. One swapped or written over is read whole again.
TAILS: dict = {}
BEFORE = 64

# An iTerm pane id. launch.py prints one for every browser it opens or keeps.
PANE = re.compile(r"[0-9A-F]{8}-(?:[0-9A-F]{4}-){3}[0-9A-F]{12}")


def tail(path: str) -> list:
    """A transcript's last records, oldest first, shared: read it, never change it."""
    st = stood(path) if path else None
    if st is None or not stat.S_ISREG(st.st_mode):
        return []
    try:
        mark = (st.st_ino, st.st_size, st.st_mtime_ns)
        kept = TAILS.get(path)
        if kept and kept[0] == mark:
            return kept[1]
        # A seek lands mid-line, so only a line starting past `first` is whole.
        first = st.st_size - TAIL if st.st_size > TAIL else -1
        found, starts, at, before = [], [], max(0, first), b""
        with open(path, "rb") as f:
            if kept and kept[0][0] == st.st_ino and at <= kept[3] <= st.st_size:
                f.seek(kept[3] - len(kept[4]))
                if f.read(len(kept[4])) == kept[4]:
                    at, before = kept[3:5]
                    # A line half written then is read again whole.
                    still = [(d, s) for d, s in zip(kept[1], kept[2]) if first < s < at]
                    found, starts = [d for d, _ in still], [s for _, s in still]
            f.seek(at)
            lines = f.read(st.st_size - at).splitlines(keepends=True)
    except OSError:
        return []
    start = at
    for line in lines:
        if start > first:
            for words in line.decode("utf-8", "ignore").splitlines():
                try:
                    d = json.loads(words)
                except ValueError:
                    continue
                if isinstance(d, dict):
                    found.append(d)
                    starts.append(start)
        start += len(line)
        if line.endswith(b"\n"):
            at, before = start, (before + line)[-BEFORE:]
    TAILS[path] = (mark, found, starts, at, before, {})
    return found


def of_tail(path: str, read):
    """What `read` answers of tail(path)'s records, read again only once the tail moved."""
    got, kept = tail(path), TAILS.get(path)
    if not kept or kept[1] is not got:
        return read(got)
    if read not in kept[5]:
        kept[5][read] = read(got)
    return kept[5][read]


def browsers(path: str) -> list:
    """Every browser pane launch.py opened or kept since my last prompt, by the id it printed."""
    return list(of_tail(path, printed))


def printed(records: list) -> list:
    """browsers(), read in a transcript's records."""
    found, asked = [], set()
    for d in records:
        origin, message = d.get("origin"), d.get("message")
        if isinstance(origin, dict) and origin.get("kind") == "human":
            found, asked = [], set()
            continue
        content = message.get("content") if isinstance(message, dict) else None
        for b in content if isinstance(content, list) else []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use" and "launch.py browser" in str(
                    (b.get("input") or {}).get("command", "")):
                asked.add(b.get("id"))
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in asked:
                found += PANE.findall(json.dumps(b.get("content")))
    return found


def pid_of(record: dict, live: dict | None = None) -> int:
    """A registered session's pid now, or 0 when it is not running."""
    live = claude_records() if live is None else live
    found = live.get(record.get("session_id", ""))
    if found:
        return int(found["pid"])
    # The claim's pid goes stale on a restart. Nothing published means files moved, not every session ended.
    if not live and ports.alive(record.get("pid", 0)):
        return int(record["pid"])
    return 0


def number_of(session_id: str, held: dict | None = None) -> str | None:
    """The number this session already holds, or None."""
    if not session_id:
        return None
    held = entries() if held is None else held
    return next((k for k, v in held.items()
                 if v.get("session_id") == session_id), None)


def free(number: str, held: dict, live: dict | None = None) -> bool:
    """Whether a number is free to hand out: no running session, work, plan or launch holds it."""
    # Work can outlive its session: handing its number out would sweep it.
    entry = held.get(number)
    return ((entry is None or not pid_of(entry, live)) and not work(number)
            and not planned(number) and not reserved(number))


def write(record: dict) -> None:
    """One record, written whole, so a reader never meets half and drops the session."""
    write_whole(os.path.join(folder(record["number"]), RECORD), json.dumps(record, indent=2) + "\n")


def write_whole(path: str, text: str) -> None:
    """One file written whole, through a hidden file named for this process, then swapped in."""
    # The layer's one way, but on Python 3.9: lib/accounts.py, lib/models.py and lib/incident.py keep their own.
    into, name = os.path.split(path)
    os.makedirs(into, exist_ok=True)
    hidden = os.path.join(into, f".{name}.{os.getpid()}.tmp")
    with open(hidden, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(hidden, path)
    # A draw that writes reads its own write back.
    for old in (path, into, None) if getattr(LOOK, "seen", None) else ():
        LOOK.seen.pop(old, None)


def born(path: str) -> float:
    """A file's birth, to the fraction, its last change where none is kept."""
    # To the fraction: two tries of one deploy can share a second.
    st = os.stat(path)
    return getattr(st, "st_birthtime", st.st_mtime)


def rewrite(path: str, text: str) -> None:
    """write_whole, the new file taking the old one's birth back, for a page timing its wait from it."""
    try:
        born = os.stat(path).st_birthtime
    except OSError:
        born = 0
    write_whole(path, text)
    if born:
        os.utime(path, (born, born))  # a time set before a file's birth moves its birth
        os.utime(path)


def repane(number: str, pane: str) -> None:
    """Point one record at the pane its session sits in now; a record already gone stays gone."""
    path = os.path.join(folder(number), RECORD)
    hidden = os.path.join(folder(number), f".{RECORD}.{os.getpid()}.tmp")
    try:
        with open(path) as f:
            record = json.load(f)
        if record.get("pane") == pane:
            return
        record["pane"] = pane
        # write_whole's swap, with no folder made: one gone stays gone.
        with open(hidden, "w", encoding="utf-8") as f:
            f.write(json.dumps(record, indent=2) + "\n")
        if os.path.exists(path):
            os.replace(hidden, path)
        else:
            os.remove(hidden)
    except (OSError, ValueError):
        return

