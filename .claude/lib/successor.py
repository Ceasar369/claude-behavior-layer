#!/usr/bin/env python3
"""successor.py — who drives each seat, and so who hands it over, and when."""

import os
import re
import shlex
import subprocess
import sys
import time

import advising
import context
import drive
import follow
import night
import plans
import registry
import transcripts
import wake
import yes
from commands import HELD, last_line

# What a seat drives, in its own folder: each session by number, the topic
# of a partial drive or "" for a full one, when it was taken, and what
# lib/follow.py keeps for a follow too: its identity and its bookmark.
#   {"22": {"topic": "the awaiting wording", "taken": "2026-10-12T14:31:02", "order": true,
#           "title": "22-copy-fix", "session": "<id>", "bookmark": "2026-10-12T14:30:40"}}
# A pane taken at its launch also keeps why it was launched: "for": "test".
# Written at the take, never inferred from a wait: a session may wait on another only to read it.
FILE = "driving.json"

# Why a pane was launched, when its launcher drives it from launch: tools/launch.py --for.
LAUNCHED = ("test", "help", "night")

# The topic my advisor drives a session it launched on, until it answers it: say_back().
SAY_BACK = "its say-back"
# A first message asking its session to wait for my confirm, as session-new writes a team's. Any other starts by itself.
CONFIRM = re.compile(r"\bonce I confirm\b", re.I)

# The one wait a seat runs, on every session it drives and follows, each
# on the bookmark its record keeps: tools/transcript.py's.
WAIT = "python3 .claude/tools/transcript.py wait --awake"

# A line typed into a pane through panes.py, as its typer's transcript shows it.
SAY = re.compile(r"panes\.py\s+say\b")
# A backtick or a $ a double-quoted line escapes, as the shell types it.
ESCAPED = re.compile(r"\\([`$])")


# The hook that saves a session's files as it stops.
SHIP = os.path.join(registry.ROOT, ".claude", "hooks", "8-ship.py")


def saved(*numbers: str, dry: bool = False, sure: bool = False) -> tuple:
    """Sessions NUMBERS' own files saved in one commit before their end: what the save says, then whether a hold kept any.

    DRY reads what the save would meet, and saves nothing: None for the hold when it crashed. SURE, a crash holds too."""
    got = subprocess.run([sys.executable, SHIP, "own", *numbers, *(["--dry"] if dry else [])],
                         cwd=registry.ROOT, capture_output=True, text=True)
    if got.returncode in (0, HELD):
        return got.stdout.strip(), got.returncode == HELD
    if dry:
        return last_line(got), None
    # A crash never holds a stop but a stage's: the files stay on disk, and the next push takes them.
    return f"Its files were not saved: {last_line(got)}", sure


def plain(text: str) -> str:
    """A line, spacing aside."""
    return " ".join(text.split())


def shell_words(text: str) -> list | None:
    """TEXT's words as the shell reads them, or None when it cannot."""
    lex = shlex.shlex(text, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    try:
        return [ESCAPED.sub(r"\1", w) for w in lex]
    except ValueError:
        return None


def said_to(words: list, nn: str) -> list:
    """Each line WORDS type into session NN, through `say --to NN --line …`."""
    out = []
    for i, w in enumerate(words[:-1]):
        if w == "say" and "--to" in words[i:] and "--line" in words[i:]:
            to, at = words.index("--to", i) + 1, words.index("--line", i) + 1
            if max(to, at) < len(words) and re.fullmatch(r"\d{1,2}", words[to]) and int(words[to]) == int(nn):
                out.append(words[at])
    return out


# A say's quoted --line text, read when no shell reading holds.
QUOTED = re.compile(r"""--line\s+(?:"((?:\\.|[^"\\])*)"|'([^']*)')""", re.S)


def said_in(command: str, nn: str) -> list:
    """Each line COMMAND types into session NN."""
    out = []
    for hit in SAY.finditer(command):
        # Read from the say's own first word, so no quote before it, as a heredoc's apostrophe, pairs with one in it.
        rest = command[hit.start():]
        ends = [i for i, c in enumerate(rest) if c == "\n"] + [len(rest)]
        read = next((w for e in ends if (w := shell_words(rest[:e])) is not None and said_to(w, nn)), None)
        if read is not None:
            out.append(said_to(read, nn)[0])
        # A say to NN no reading holds still counts: its quoted --line text.
        elif re.match(rf"panes\.py\s+say\s+--to\s+0?{int(nn)}\b", rest) and (q := QUOTED.search(rest)):
            out.append(ESCAPED.sub(r"\1", q.group(1) if q.group(1) is not None else q.group(2)))
    return out


def typed_by(mm: str, nn: str) -> set:
    """Every line seat MM's transcript shows it typed into session NN through panes.py say, spacing aside."""
    path = (registry.entries().get(mm) or {}).get("transcript", "")
    if not os.path.isfile(path):
        return set()
    found = set()
    for d in transcripts.records(path):
        for b in (d.get("message") or {}).get("content") or []:
            command = str((b.get("input") or {}).get("command", "")) if isinstance(b, dict) else ""
            if SAY.search(command):
                found |= {plain(line) for line in said_in(command, nn)}
    return found


def line(nn: str) -> str:
    """The line seat NN's successor drives on with while its drive is on, else empty."""
    d = drive.read(nn)
    return f"{drive.DRIVE} {' '.join(drive.words(d))}" if drive.driving(d) and drive.words(d) else ""


def due(nn: str) -> tuple:
    """Seat NN's context and the handover threshold, in whole percent, and whether it is handed over."""
    pct = context.percent(registry.entries().get(nn) or {}, registry.claude_records())
    return pct, limit(), pct is not None and pct >= limit()


def limit() -> int:
    """The one handover threshold, every seat's: System's."""
    return context.threshold()


def path(mm: str) -> str:
    """Seat MM's drives."""
    return os.path.join(registry.folder(mm), FILE)


def taken(mm: str) -> dict:
    """What seat MM took to drive, by number, or {} when it took nothing."""
    return {n: {**r, "topic": str(r.get("topic", "")), "taken": str(r.get("taken", ""))}
            for n, r in follow.records(path(mm)).items()}


# My words asking a drive, and those ending one, which ask none.
ASKS = re.compile(r"(?i)\bdriv(?:e|es|ing)\b")
UNASKS = re.compile(r"(?i)\bstop\s+driving\b")
# My words asking a drive of what they launch, which holds no number yet: "Launch a session for it, and drive it."
DRIVE_IT = re.compile(r"(?i)\bdriv(?:e|ing)\s+(?:it|them|both|all|each|(?:this|that|the)\s+(?:session|team))\b")
# A file's sentence opening on that order, never one telling who drives whom.
ORDERS = re.compile(r"(?im)(?:^(?:[\s>*-]|\d+\.\s)*|[.!?:]\s+)(?:please\s+)?(?:partially\s+)?drive\s[^.!?\n]*")
# A session's number in my words: 22 in "drive 22.", never the 1 of C1 or /1-team.
NUMBER = re.compile(r"(?<![\w/.-])(\d{1,2})(?![\w-]|\.\d)")


def asks(words: str, nn: str) -> bool:
    """Whether WORDS ask a drive of session NN, naming it by its number."""
    return bool(ASKS.search(words)) and not UNASKS.search(words) and int(nn) in map(int, NUMBER.findall(words))


def orders(words: str, at: str, nn: str) -> bool:
    """Whether my message WORDS, sent AT, asks a drive of session NN, itself or through a file it hands."""
    # A brief also tells who drives whom: only a sentence opening on the order is one.
    return asks(words, nn) or any(asks(m.group(0), nn) for text in yes.handed(words, at) for m in ORDERS.finditer(text))


def i_ordered(mm: str, nn: str) -> bool:
    """Whether my words in seat MM's conversation order its drive of the session NN holds, and none ended it since."""
    import typist  # its own imports reach this module's, so it is named at the first ask
    held = registry.entries()
    began = next((s for p in [*transcripts.handed(nn), transcripts.of(held.get(nn))] if os.path.isfile(p)
                  for d in transcripts.records(p) if (s := transcripts.stamp(d))), "")
    said, kept = [], typist.into(mm)
    for p in [*transcripts.handed(mm), transcripts.of(held.get(mm))]:
        if os.path.isfile(p):
            said += [(transcripts.stamp(d), w) for d, w in yes.each(transcripts.records(p))
                     if not typist.typer(kept, transcripts.mine(d), transcripts.stamp(d))]
    # Numbers are reused: only my last message before its launch, and those since, can mean this session.
    before = [m for m in said if m[0] < began][-1:]
    got = any(orders(w, at, nn) or DRIVE_IT.search(w) and not UNASKS.search(w) and not NUMBER.search(w)
              for at, w in before)
    for at, w in said:
        if at < began:
            continue
        if UNASKS.search(w) and int(nn) in map(int, NUMBER.findall(w)):
            got = False
        elif orders(w, at, nn):
            got = True
    return got


def take(mm: str, numbers: list, topic: str = "", launched: str = "", pressed: bool = False) -> list:
    """Seat MM takes each session to drive, partially on `topic`; returns each refusal, as (number, its driver)."""
    # `order` keeps whether I ordered the drive, by my words, my PRESSED button or my goodnight: then each ask is MM's, always.
    # `night` keeps the goodnight that handed it over: letgo() frees it once that night ended.
    held = registry.entries()
    if str(held.get(mm, {}).get("title", "")).endswith("-thinker"):  # a thinker drives no session
        return [(n, mm) for n in numbers]
    # One driver per session: nothing is written while any is refused.
    others = {n: by for n, by in driven_all(held).items() if by != mm}
    refused = [(n, others[n]) for n in numbers if n in others]
    if refused:
        return refused
    topic = " ".join(topic.split())
    nights = {n: night.hands(mm, n) for n in numbers}
    order = {n: pressed or bool(nights[n]) or i_ordered(mm, n) for n in numbers}

    def change(d):
        for n in numbers:
            kept = d.get(n)
            if kept and follow.same(kept, held.get(n), n):
                if nights[n] and not kept.get("night"):
                    # Driven already, it is driven in full tonight; release() gives its day's drive back.
                    kept.update({"day": {"topic": kept.get("topic", ""), "order": bool(kept.get("order"))},
                                 "night": nights[n], "topic": ""})
                # A successor arming its wait again changes nothing; a say-back taken bare turns full.
                if topic or kept.get("topic") == SAY_BACK:
                    kept["topic"] = topic
                kept["order"] = order[n] or bool(kept.get("order"))
                continue
            # The bookmark at the newest turn, so a session asking now is answered at once.
            d[n] = {"topic": topic, "taken": time.strftime(transcripts.STAMP), "order": order[n],
                    **follow.identity(n), "bookmark": follow.mark(n, 1),
                    **({"for": launched} if launched else {}), **({"night": nights[n]} if nights[n] else {})}
    follow.update(mm, path(mm), change)
    # A launch's own follow stays under its drive, which outranks it: release() hands it back.
    launches = follow.launches(mm)
    follow.release(mm, [n for n in numbers if n not in launches])
    return []


def waits(mm: str) -> bool:
    """Whether seat MM's one wait, a bare transcript.py wait, runs now under MM's own Claude process."""
    pid = registry.pid_of(registry.entries().get(mm) or {}, registry.claude_records())
    if not pid:
        return False
    procs = {p: (parent, command) for p, parent, command in wake.table()}
    for parent, command in procs.values():
        _, hit, rest = command.partition("transcript.py wait")
        if not hit or " --all" in rest or re.search(r"(?<!\S)\d{1,2}(?!\S)", rest.split(" --", 1)[0]):
            continue
        seen = set()
        while parent and parent not in seen:
            if parent == pid:
                return True
            seen.add(parent)
            parent = procs.get(parent, (0, ""))[0]
    return False


def say_back(mm: str, nn: str, message: str) -> None:
    """My advisor MM takes session NN, its first MESSAGE waiting for a confirm, on its say-back alone, so MM's wait wakes."""
    held = registry.entries()
    if not CONFIRM.search(message) or not advising.first(mm, held) or advising.first(nn, held) or take(mm, [nn], SAY_BACK):
        return
    if not waits(mm):  # unasked, the advisor never hears the say-back
        import stall_alarm  # it loads page, which loads launch, which loads this module
        stall_alarm.tell("Say-back", mm, f"Session {nn}, launched from your seat, says back first. "
                                         "Answer it as it speaks: your one wait arms itself as this turn ends.")


def relate(nn: str, row: dict) -> None:
    """Session NN, just launched, joins its row's advisor's list, and is driven and followed by its row's seats."""
    # My press on its launch row is my yes for each. Each seat is told, so its one wait arms as its turn ends.
    import stall_alarm  # it loads page, which loads launch, which loads this module
    if a := row.get("advisor"):
        advising.adopt(str(a), nn)
    if (d := str(row.get("driver") or "")) and not take(d, [nn], pressed=True):
        stall_alarm.tell("Drive", d, f"/team-drive {nn}")
    if f := str(row.get("follower") or ""):
        follow.take(f, nn, "my launch row", "its stop")
        stall_alarm.tell("Follow", f, f"/team-drive {nn}, watching")


def release(mm: str, numbers: list) -> None:
    """Seat MM stops driving each session; one it launched it still hears, from where its drive had read."""
    drove = taken(mm)
    read = {n: max(drove[n].get("bookmark", ""), (drove[n].get("read") or {}).get("to", ""))
            for n in follow.launches(mm) if n in numbers and n in drove}
    if read:
        follow.update(mm, follow.path(mm), lambda d: [d[n].update({"bookmark": at}) for n, at in read.items() if n in d])
    held, tonight = registry.entries(), night.goodnight().get("at")

    def drop(d):
        for n in numbers:
            r = d.pop(n, None)
            if r and "day" in r and r.get("night") != tonight and follow.same(r, held.get(n), n):
                d[n] = {**{k: v for k, v in r.items() if k not in ("day", "night")}, **r["day"]}
    follow.update(mm, path(mm), drop)


def let_go(nn: str) -> None:
    """Every seat driving, following or hearing the stop of session NN lets it go."""
    held = registry.entries()
    for mm in held:
        if any(follow.same(r, held.get(nn), nn) for p in (path(mm), follow.path(mm))
               if (r := follow.records(p).get(nn))):
            release(mm, [nn])
            follow.release(mm, [nn])


# Seat MM's Close typing a session's stop, as team-drive Step 4 types it.
CLOSE = re.compile(r"panes\.py say --to (\d{1,2})\b[^\n]*9-(?:session-)?stop")


def letgo(mm: str, nn: str, quote: str = "") -> str:
    """Why seat MM may let session NN go, or "" when nothing allows it."""
    held = registry.entries()
    kept = taken(mm).get(nn)
    if kept is None:
        return "not driven"
    if kept["topic"]:
        return "a partial drive"
    if not follow.same(kept, held.get(nn), nn):
        return "stopped"
    if kept.get("night") and kept["night"] != night.goodnight().get("at"):
        return "my night ended"
    said = (held.get(mm) or {}).get("transcript") or ""
    if not os.path.isfile(said):
        return ""
    mine = re.compile(rf"\bstop driving session 0?{int(nn)}\b", re.I)
    plain = lambda s: " ".join(s.lower().split())
    # My own words count too, so a release never waits on my typing the stop line word for word.
    quoted = plain(quote) if len(quote.split()) >= 3 else ""
    for d in transcripts.records(said):
        if transcripts.stamp(d) < kept["taken"]:
            continue
        if mine.search(transcripts.mine(d)):
            return "your stop line"
        if quoted and quoted in plain(transcripts.mine(d)):
            return "your words"
        for b in (d.get("message") or {}).get("content") or []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                hit = CLOSE.search(str((b.get("input") or {}).get("command", "")))
                if hit and int(hit.group(1)) == int(nn):
                    return "its close"
    return ""


def drivers(held: dict | None = None) -> dict:
    """Each session a seat took to drive and still holds, by number, and the driver's seat."""
    held = registry.entries() if held is None else held
    return {n: mm for mm in held for n, r in taken(mm).items()
            if n != mm and follow.same(r, held.get(n), n)}


def launched(mm: str, held: dict | None = None, why: tuple = LAUNCHED) -> list:
    """Each pane seat MM launched for one of `why` and drives, still running, by number."""
    held = registry.entries() if held is None else held
    return sorted(n for n, r in taken(mm).items()
                  if r.get("for") in why and n != mm and follow.same(r, held.get(n), n))


def topics(held: dict | None = None) -> dict:
    """The topic of each session driven partially, by number."""
    held = registry.entries() if held is None else held
    found = drivers(held)
    return {n: r["topic"] for mm in set(found.values()) for n, r in taken(mm).items()
            if found.get(n) == mm and r["topic"]}


def driven(nn: str, held: dict | None = None) -> str:
    """The seat driving session NN, taken or under a team lead's drive, or "" when none does."""
    held = registry.entries() if held is None else held
    return _seat(nn, drivers(held), plans.owners(held))


def driven_all(held: dict | None = None) -> dict:
    """driven() for every session at once, each driven one by number with its driver's seat."""
    held = registry.entries() if held is None else held
    found, owned = drivers(held), plans.owners(held)
    return {nn: seat for nn in held if (seat := _seat(nn, found, owned))}


def _seat(nn: str, found: dict, owned: dict) -> str:
    """driven()'s answer, from drivers() and plans.owners() read once."""
    if seat := found.get(nn):
        return seat
    seat, k = owned.get(nn, ("", ""))
    d = drive.read(seat) if seat else {}
    if not drive.driving(d) or plans.with_me(plans.mission(seat, k)):
        return ""
    p = plans.plan(seat)
    stages = p.get("stages", [])
    letter = next((plans.stage(p, i) for i, s in enumerate(stages)
                   if any(m.get("id") == k for m in s.get("missions", []))), "")
    words = drive.words(d)
    return seat if drive.PLAN in words or k in words or letter in words else ""


def driving(nn: str, held: dict | None = None) -> bool:
    """Whether seat NN drives or follows others now, and so hands itself over."""
    return bool(watching(nn, held)) or drive.driving(drive.read(nn))


def watching(nn: str, held: dict | None = None) -> list:
    """Every session seat NN drives or follows now, by number: what its one wait covers."""
    held = registry.entries() if held is None else held
    found = {n for n, r in taken(nn).items() if n != nn and follow.same(r, held.get(n), n)}
    return sorted(found | set(follow.following(nn, held)))
