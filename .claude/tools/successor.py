#!/usr/bin/env python3
"""successor.py — what a driver drives, what it hands over now, and the handover itself.

  successor.py take 30 31 32               30 takes 31 and 32, a full drive
  successor.py take 30 22 --topic "T"      30 takes 22, a partial drive on topic T
  successor.py release 30 22               30 lets 22 go
  successor.py release 30 22 --for-you "P" 30 steps back from 22 on P, a point only I rule
  successor.py due 30 31 32                each session 30 drives, then 30 itself
  successor.py hand 31 --by 30             hand seat 31 over, for its driver 30

take writes the drive down, in the driver's folder: lib/successor.py's
FILE. 1100's wheel and the Handover page read only that, never a wait.
A session another seat drives is refused: one driver per session. A
thinker, its title ending -thinker, takes none: 3-thinker's Step 5. take
says one line for each session, and fails on a refusal, writing nothing.

A drive inside a flow's chain is taken on my one press: a session the
seat launched, as its record's `by` says, a mission on its plan, a team
whose lead its drive seats, the thinker of a row of teams it holds, or
one it drives already. Any other drive is
custom, and takes my latest words in the seat's own conversation: they
ask a drive, or session-control, naming the session by its number, or
say yes to the seat's last turn, whose Ruling asked that drive, naming
it so. No drive of it ended since. My words, or a conversation that cannot be
read, refuse it: unasked().

A drive replaces the seat's follow of that session, and says so. The
seat's one wait hears a take, so a session joining never stops it. A
take's last line names that wait, as one step with the take: the one
wait, transcript.py wait naming no session, running under the seat's own
Claude process, hears it now; or none runs, and the line names the
command to arm, in the background.
release lets each go, once a partial drive's topic is saved, once a
drive closes its session, on my stop line, or, with --for-you, on a
point only I rule: the drive steps back to me until my line "Drive
session NN again." takes it back. Any other let-go is
refused, writing nothing: lib/successor.py's letgo().

A driver or a follower asks due once each finish is handled, before it
arms its wait again: its own number, then each session it drives. It reads each one's
context against the threshold set on System, as lib/successor.py's due()
does, and says one line for each, its own last:

  Close 30: its plan ended. Close it now, before any wait: `…`.
  Hand over 31: 64%, past 60%.
  Wait for 32: 66%, past 60%, still working.
  Drive on 33: 41%, under 60%.
  Drive on 34: 72%, under 92%. Past 70%: ask your thinker, once, to split it.
  Hand over: 74%, past 70%.
  Drive on: 41%, under 70%.
  Driven by 10: it hands you over.

Close 30 means: a team's lead it drives ended its plan, drive.py end's.
Run close 30 now, before the wait is armed again. Hand over 31 means: run hand 31 now, in the background, and answer 31's
finish meanwhile. Wait for means: nothing is typed now. A session still
working is turned to its driver by its wrap-up. One capped, erring, held
by a dialog or gone is session-control Step 2's. Hand over, for itself,
means: run session-handover now, and arm no wait. Driven by means: its
own driver hands it over, never itself.

hand types /handover-prepare, then /handover-resume, into the seat's
pane, as the Handover page's press does, picking nothing: the successor
launches on what lib/handover.py's carried() keeps, else the order's
next account, and the model and effort set on System. It says one line,
with "successfully" once the successor holds the seat.

  successor.py close 30 --by 09            09 closes 30, a session it drives

close is how a driver, or a team lead, closes a session it drives once
its work is finished, with no word of mine. A team lead also closes a
mission of its own plan, its drive on or not. In order: it asks the
session for its report, through /session-report, when none is written
yet, and exits 2: run close again once that turn ends. Then it keeps
the session's folder, its report among it, and its conversation, in the
closer's reports/<id>/, as lib/drive.py's keep() does: <id> is its
mission's id under a team's lead, else its title. Then it types its
stop, and lets it go.

It refuses, exit 1, a session it neither drives nor plans, one still working,
capped, erring, full or held by a dialog, and one I still speak to,
naming what waits:

  its own wave not closed;
  an item of its newest wave moved to chat, and no line since that wave
  was sent, typed by me or carried down by its closer;
  its last turn asking a Ruling, an Action or an Answer of me;
  a line I typed into it since the drive took it, after the last line
  its closer typed;
  my push watcher's note, lib/transcripts.py's WATCH, typed into it since
  the drive took it, until a turn of its own ends after it. Then its
  closer's check judges its work: the note is the watcher's, never mine.

A line its closer typed is one its transcript shows typed through
`panes.py say --to NN`, read as the shell reads it, whatever command
follows it, run in the background or not, or the session's first line
when its closer launched it. A line any session typed through panes.py say,
loop or script, or a launch typed, is that typer's: lib/typist.py keeps it.
So is its mission's own launch line, its record naming a launcher or not.
A slash command, a helper's report, the keep-warm
line, my timer's line, lib/standstill.py's TIMER, and the first line of a session no drive took, its mission's, are
nobody's. So are my picks on a prototype's page, `g2/v1 — …`, once its
mission's lock-in objective is marked, as lib/missions.py reads it. Any
other line is mine, typed into its pane or sent from 1100.

A refusal over a typed line alone, its report written, keeps the session's
work, and names its route: no word of mine, `/reaper` ends it.

A session gone, its process ended, has no Claude to stop: close keeps
what its folder still holds, and says so. A session stopped already
keeps its conversation alone.
"""

import argparse
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import context  # noqa: E402
import drive  # noqa: E402
import finish  # noqa: E402
import follow  # noqa: E402
import handover  # noqa: E402
import hear  # noqa: E402
import launch  # noqa: E402
import missions  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import standstill  # noqa: E402
import successor # noqa: E402
import transcripts  # noqa: E402
import typist  # noqa: E402
import wake  # noqa: E402
import waves  # noqa: E402

# What close types: the report it asks for, then the stop.
ASK = "/session-report"
STOP = "/9-session-stop now"
# How a refusal over a typed line opens.
TYPED = "I typed into it at"
# Seconds close waits for a typed stop to end its session.
STOPPING = 60
# A finish whose session is not done with its turn yet.
BUSY = ("working", "blocked", "capped", "error", "full")
# My pick, as a prototype page's Send types it: g2/v1, its looks, its note.
PICK = re.compile(r"g\d+/v\d+\b")
# My words asking a drive, and those ending one, which ask none.
ASKS = re.compile(r"(?i)\bdriv(?:e|es|ing)\b|/session-control\b")
UNASKS = re.compile(r"(?i)\bstop\s+driving\b")
# My yes to a Ruling, as I type it: "confirmed. proceed" is one too.
YES = re.compile(r"(?i)\s*(?:yes|yeah|yep|agreed?|ok(?:ay)?|confirm(?:ed)?|proceed|go ahead|sure)\b")
# A session's number in my words: 22 in "drive 22.", never the 1 of C1 or /1-team.
NUMBER = re.compile(r"(?<![\w/.-])(\d{1,2})(?![\w-]|\.\d)")
# A drive's end, as its seat ran it: a release, or a close, naming the session.
ENDS = re.compile(r"successor\.py\s+(?:release\s+\d{1,2}((?:\s+\d{1,2})+)|close\s+(\d{1,2}))")


def latest(path: str) -> tuple | None:
    """My latest words in transcript PATH, as (stamp, words, the text the
    seat said last before them): ("", "", "") when it holds none of mine,
    None when it cannot be read. The tail is read first, the whole file
    only when it holds none of mine."""
    if not (path and os.path.isfile(path)):
        return None
    try:
        for got in (registry.tail(path), transcripts.records(path)):
            found, before = None, ""
            for d in got:
                if d.get("type") == "assistant":
                    before = transcripts.texts(d.get("message") or {}).strip() or before
                elif d.get("type") in ("user", "attachment") and (w := transcripts.mine(d)):
                    found = (transcripts.stamp(d), w, before)
            if found:
                return found
    except OSError:
        return None
    return "", "", ""


def asks(words: str, nn: str) -> bool:
    """Whether WORDS ask a drive of session NN, naming it by its number."""
    return bool(ASKS.search(words)) and not UNASKS.search(words) and int(nn) in map(int, NUMBER.findall(words))


def agreed(words: str, before: str, nn: str) -> bool:
    """Whether WORDS are my yes to the seat's last turn, whose Ruling asked
    a drive of NN, naming it by its number."""
    ruling = next((ln.split("Ruling:", 1)[1] for ln in reversed(before.splitlines()) if "Ruling:" in ln), "")
    return bool(YES.match(words)) and asks(ruling, nn)


def ended(path: str, nn: str, since: str) -> bool:
    """Whether transcript PATH's seat ended a drive of NN since `since`:
    released it, closed it, or typed its stop."""
    for d in transcripts.records(path):
        if d.get("type") != "assistant" or transcripts.stamp(d) < since:
            continue
        for b in (d.get("message") or {}).get("content") or []:
            command = str((b.get("input") or {}).get("command", "")) if isinstance(b, dict) else ""
            hits = [int(n) for m in ENDS.finditer(command) for n in (m.group(1) or m.group(2)).split()]
            hits += [int(m.group(1)) for m in successor.CLOSE.finditer(command)]
            if int(nn) in hits:
                return True
    return False


def chained(mm: str, nn: str, held: dict) -> bool:
    """Whether seat MM's drive of NN sits in a flow's chain, read from the
    records, never guessed: MM launched it, it is a mission on MM's plan,
    MM's drive seats it as a team's lead, MM holds a row of teams with no
    driver and it answers for that drive as its thinker, or MM drives it already."""
    row = drive.autonomous(mm)
    return ((held.get(nn) or {}).get("by") == mm or plans.owners(held).get(nn, ("", ""))[0] == mm
            or registry.driver_of(nn) == mm or successor.drivers(held).get(nn) == mm
            or bool(row.get("chain")) and str(row.get("answers") or row.get("thinker") or "") == nn)


def unasked(mm: str, nn: str, held: dict) -> str:
    """Why seat MM may not take NN, one line, or "" when it may: inside
    a chain, or a custom drive my latest words ask."""
    if chained(mm, nn, held):
        return ""
    path = (held.get(mm) or {}).get("transcript", "")
    got = latest(path)
    if got is None:
        return (f"Refused {nn}: this seat's conversation cannot be read, so my latest words cannot be checked. "
                "Nothing taken.")
    at, words, before = got
    if not asks(words, nn) and not agreed(words, before, nn):
        return (f"Refused {nn}: my latest words ask no drive of session {nn}. A drive outside a flow's chain "
                f"takes my words naming its session, or my \"yes\", \"confirmed\" or \"proceed\" to a Ruling "
                f"naming that drive of session {nn}. Nothing taken.")
    try:
        if ended(path, nn, at):
            return (f"Refused {nn}: a drive of it ended since my latest words. A new drive takes my words again. "
                    "Nothing taken.")
    except OSError:
        return (f"Refused {nn}: this seat's conversation cannot be read, so my latest words cannot be checked. "
                "Nothing taken.")
    return ""


def waits(mm: str) -> bool:
    """Whether seat MM's one wait runs now: transcript.py wait naming no
    session and no results file, under MM's own Claude process."""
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


def seat(n: str) -> str:
    if not re.fullmatch(r"\d{1,2}", n):
        sys.exit(f"{n}: a seat's number, like 31.")
    return f"{int(n):02d}"


plain = successor.plain


def lines(nn: str, mm: str, since: str) -> list:
    """Each line typed into session NN, oldest first, as (stamp, words, who):
    "me", its closer MM, "command" for a slash command, "watcher" for my
    push watcher's note, "pick" for my
    pick once my lock-in is marked, or the number of another session that
    typed it, lib/typist.py's, or of the lead whose mission's launch line
    it is. Lines before `since`, the drive's take,
    and nobody's lines, are left out. Its first line is MM's when MM
    launched it, as its record's `by` says: the take follows the launch
    within a second, so the line may share the take's stamp."""
    held = registry.entries()
    rec = held.get(nn) or {}
    path = rec.get("transcript", "")
    if not os.path.isfile(path):
        return []
    theirs, out, first = successor.typed_by(mm, nn), [], True
    launched, kept = rec.get("by") == mm, typist.into(nn)
    lead, k = plans.owners(held).get(nn, ("", ""))
    file = (plans.mission(lead, k) or {}).get("file") if lead else ""
    told = launch.told(file) if file else ""
    locked = missions.locked_in(nn)
    for d in transcripts.records(path):
        if d.get("type") not in ("user", "attachment") or not (said := transcripts.mine(d)):
            continue
        at, opening, first = transcripts.stamp(d), first, False
        by = typist.typer(kept, said, at) or (lead if said == told else "")
        if (at < since if since else opening) or transcripts.warms(d) or transcripts.REPORT.match(said) \
                or said.startswith(standstill.TIMER):
            continue
        who = "command" if said.startswith("/") else "watcher" if said.startswith(transcripts.WATCH) \
            else mm if plain(said) in theirs or opening and launched else by if by \
            else "pick" if locked and PICK.match(said) else "me"
        out.append((at, said, who))
    return out


def turned(nn: str, at: str) -> bool:
    """Whether session NN's last turn is its own, ended after the stamp `at`."""
    path = (registry.entries().get(nn) or {}).get("transcript", "")
    said = transcripts.turns(path, nn) if os.path.isfile(path) else []
    return bool(said) and said[-1][0] == f"Session {nn}" and said[-1][3] > at


def speaks(nn: str, mm: str, f: dict) -> list:
    """What of session NN still waits on me, one phrase each: [] when nothing."""
    why = []
    wave, head, left = waves.open_wave(nn)
    if wave:
        why.append(f"its wave {wave} is not closed" + (f", unanswered: {'; '.join(left)}" if left else ""))
    said = lines(nn, mm, successor.taken(mm).get(nn, {}).get("taken", ""))
    k, _, head, items = waves.newest(nn)
    moved = [f"{it['n']} · {it['title']}" for it in items
             if plain(str(it.get("feedback", ""))) == page.tool("clarify-page").MOVED]
    if moved:
        sent = max([at for at, words, _ in said if words.startswith(waves.then(head))] or [""])
        if not any(who in ("me", mm) and at > sent for at, _, who in said):
            why.append(f"wave {k}'s item {'; '.join(moved)} moved to chat, and I have not answered it there")
    if f["kind"] == "asking" and follow.ASKS.match(f.get("move") or ""):
        why.append(f"its last turn asks of me: {f['move']}")
    # Another session's line answers nothing of mine, so it never hides a line I typed before it.
    talk = [(at, words, who) for at, words, who in said if who in ("me", mm)]
    if talk and talk[-1][2] == "me":
        why.append(f"{TYPED} {talk[-1][0][11:16]}, after its closer last did: "
                   f"\"{plain(talk[-1][1])[:80]}\"")
    noted = [at for at, _, who in said if who == "watcher"]
    if noted and not turned(nn, noted[-1]):
        why.append(f"my push watcher typed into it at {noted[-1][11:16]}, and no turn of its ended since")
    return why


def close(nn: str, mm: str) -> tuple:
    """Seat MM closes session NN, as the docstring says: (its lines, exit code)."""
    held = registry.entries()
    kept_rec = successor.taken(mm).get(nn)
    rec = held.get(nn)
    owner = plans.owners(held).get(nn, ("", ""))
    if rec and owner[0] != mm and successor.driven(nn, held) != mm or not rec and kept_rec is None:
        return [f"Refused {nn}: session {mm} does not drive it. Nothing closed."], 1
    k = owner[1] if owner[0] == mm else (rec or kept_rec or {}).get("title") or nn
    f = finish.read(nn) if rec else finish.found("stopped")

    def keep() -> str:
        got = drive.keep(mm, k, nn)
        return f"Kept {len(got)} file{'s' if len(got) != 1 else ''} in " \
               f"{os.path.relpath(drive.report(mm, k), registry.ROOT)}."

    if f["kind"] in ("gone", "stopped"):
        said = keep()
        successor.release(mm, [nn])
        if f["kind"] == "stopped":
            return [f"Session {nn} stopped already: its conversation alone was left. {said}", f"Released {nn}."], 0
        return [f"Session {nn} is gone: its process ended with no stop. {said} Its seat stays until "
                f"`/reaper {nn}` ends it.", f"Released {nn}."], 0
    if f["kind"] in BUSY:
        return [f"Refused {nn}: it is still {finish.word(f)}. Nothing closed. Close it again once its turn ends."], 1
    if why := speaks(nn, mm, f):
        out = [f"Refused {nn}: I still speak to session {nn}. " + "; ".join(why) + ". Nothing closed."]
        # A typed line alone holds it, its report written: the refusal keeps its work, and names the route.
        if len(why) == 1 and why[0].startswith(TYPED) and os.path.isfile(os.path.join(registry.folder(nn), follow.REPORT)):
            out.append(f"{keep()} That line is a word of mine → it holds. No word of mine → `/reaper {nn}` ends it, "
                       f"once you checked its work, and this refusal goes to the session above you and my advisor.")
        return out, 1
    if not os.path.isfile(os.path.join(registry.folder(nn), follow.REPORT)):
        if said := typed_into(nn, ASK):
            return [f"Refused {nn}: {said}"], 1
        return [f"Asked session {nn} for its report. Close it again once that turn ends."], 2
    said = keep()
    if refused := typed_into(nn, STOP):
        return [said, f"Refused {nn}: {refused} Its drive stays. Close it again."], 1
    stopped = hear.until(lambda: nn not in registry.entries(), [registry.WORK], seconds=STOPPING)
    successor.release(mm, [nn])
    return [said, f"Session {nn} stopped." if stopped
            else f"Typed session {nn}'s stop. It had not stopped after {STOPPING} seconds.", f"Released {nn}."], 0


def typed_into(nn: str, line: str) -> str:
    """Type one line into session NN's pane. "" once typed, else why not."""
    why, _, pane = page.typable(nn, ("idle", "shell"))
    if why:
        return why
    return "" if panes.say(pane, line) else f"iTerm did not take the line for session {nn}'s pane."


def main_close(number: str, by: str) -> None:
    said, code = close(seat(number), seat(by))
    print("\n".join(said))
    sys.exit(code)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="verb", required=True)
    d = sub.add_parser("due")
    d.add_argument("number")
    d.add_argument("drives", nargs="*")
    h = sub.add_parser("hand")
    h.add_argument("number")
    h.add_argument("--by", required=True)
    t = sub.add_parser("take")
    t.add_argument("number")
    t.add_argument("drives", nargs="+")
    t.add_argument("--topic", default="")
    r = sub.add_parser("release")
    r.add_argument("number")
    r.add_argument("drives", nargs="+")
    r.add_argument("--for-you", dest="point", default="")
    c = sub.add_parser("close")
    c.add_argument("number")
    c.add_argument("--by", required=True)
    args = ap.parse_args()

    if args.verb == "close":
        main_close(args.number, args.by)

    if args.verb == "take":
        me, them = seat(args.number), [seat(n) for n in args.drives]
        if me in them:
            sys.exit(f"Refused {me}: it is this seat. Nothing taken.")
        held = registry.entries()
        if refused := [why for nn in them if (why := unasked(me, nn, held))]:
            print("\n".join(refused))
            sys.exit(1)
        followed = follow.following(me)
        if refused := successor.take(me, them, args.topic):
            for nn, by in refused:
                print(f"Refused {nn}: a thinker drives no session. Nothing taken." if by == me
                      else f"Refused {nn}: session {by} drives it. Nothing taken.")
            sys.exit(1)
        what = f"a partial drive on {' '.join(args.topic.split())}" if args.topic.strip() else "a full drive"
        for nn in them:
            print(f"Taken {nn}: {what}." + (" Its follow ends: the drive wakes you on its every turn."
                                            if nn in followed else ""))
        print(f"Your one wait runs: it hears {follow.said(them)} now. Arm nothing." if waits(me)
              else f"No wait runs for seat {me}. Arm it now, in the background: `{successor.WAIT}`.")
        return

    if args.verb == "release":
        me, them = seat(args.number), [seat(n) for n in args.drives]
        if refused := [nn for nn in them if not successor.letgo(me, nn, args.point)]:
            for nn in refused:
                print(f"Refused {nn}: a full drive lets go only on its close, "
                      f"on the line \"Stop driving session {nn}.\", "
                      f"or --for-you naming a point only I rule. Nothing released.")
            sys.exit(1)
        successor.release(me, them)
        for nn in them:
            print(f"Released {nn}.")
        return

    if args.verb == "hand":
        said = handover.hand(seat(args.number), seat(args.by))
        print(said)
        sys.exit(0 if "successfully" in said else 1)

    me = seat(args.number)
    for nn in map(seat, args.drives):
        if drive.state(nn) == "ended" and nn in successor.taken(me):
            print(f"Close {nn}: its plan ended. Close it now, before any wait: "
                  f"`python3 .claude/tools/successor.py close {nn} --by {me}`.")
            continue
        pct, limit, go = successor.due(nn)
        f = finish.read(nn)
        rec = registry.entries().get(nn) or {}
        # A report, or a Wait naming a session, reads as itself while the
        # session's own work still runs. It is handed over once that work ends.
        runs = f["kind"] == "working" or wake.waiting(registry.claude_records().get(rec.get("session_id")), rec)
        if pct is None:
            print(f"Drive on {nn}: no context read.")
        elif not go:
            full = runs and pct >= context.FAULT and successor.mission(me, nn, registry.entries())
            print(f"Drive on {nn}: {pct}%, under {limit}%."
                  + (f" Past {context.SPLIT}%: ask your thinker, once, to split it." if full and pct >= context.SPLIT
                     else f" Past {context.FAULT}%: read it for a fault. Split its work or its tests, "
                          f"or keep it and launch ready work beside it." if full else ""))
        elif runs or f["kind"] in ("blocked", "capped", "error", "gone", "stopped"):
            print(f"Wait for {nn}: {pct}%, past {limit}%, {'still working' if runs else finish.word(f)}.")
        else:
            print(f"Hand over {nn}: {pct}%, past {limit}%.")
    if by := successor.driven(me):
        print(f"Driven by {by}: it hands you over.")
        return
    pct, limit, go = successor.due(me)
    if pct is None:
        print("Drive on: no context read.")
    elif go:
        print(f"Hand over: {pct}%, past {limit}%.")
    else:
        print(f"Drive on: {pct}%, under {limit}%.")


if __name__ == "__main__":
    main()
