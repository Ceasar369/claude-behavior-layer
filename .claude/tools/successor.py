#!/usr/bin/env python3
"""successor.py — what a driver drives, what it hands over now, and the handover itself."""

USAGE = """\
  successor.py take 30 31 32              30 takes 31 and 32, a full drive
  successor.py take 30 22 --topic "T"      30 takes 22, a partial drive on topic T
  successor.py release 30 22               30 lets 22 go
  successor.py due 30 31 32                each session 30 drives, then 30 itself
  successor.py hand 31 --by 30             hand seat 31 over, for its driver 30
  successor.py hand 31 --by 30 --stuck     the same, its successor reading the mission, never the conversation first

take writes the drive down, in the driver's folder: lib/successor.py's
FILE. One driver per session, and a thinker takes none. It says one line
for each session, and fails on a refusal, writing nothing.

A drive inside a flow's chain is taken on my one press: a session the
seat launched, as lib/ties.py reads it, a mission on its plan, a team
whose lead its drive seats, the thinker of a row of teams it holds, or
one it drives already. Any other takes my latest words in the seat's own
conversation: they ask a drive naming the session by its number, or say
yes to a Ruling that did. Nothing else does: unasked().

A drive replaces the seat's follow of that session, and says so. The
seat's one wait hears it, or hooks/unwatched.py arms one as the turn ends.
release lets each go when lib/successor.py's letgo() allows it.

A driver or a follower asks due once each finish is handled, before it
ends its turn: its own number, then each session it drives. It reads each
one's context against its handover threshold, lib/successor.py's limit(),
and says one line for each, its own last. team-drive Step 6 lists them.

hand has the seat write its handover report, then types /session-resume NN
into its pane, as the Handover page's press does, picking nothing. It says
one line, with "successfully" once the successor holds the seat.
--stuck needs the session's own stuck.md, written since it took the seat.

  successor.py close 30 --by 09            09 closes 30, a session it drives
  successor.py close 30 --by 09 --keep "lessons.md: Handover: 31 resumes from it"

close is how a driver, or a team lead, closes a session it drives or plans
once its work is finished, with no word of mine, and asks no report. In
order: it commits the files the session wrote, through hooks/8-ship.py own,
keeps its conversation and any report in the closer's reports/<id>/, as
lib/drive.py's keep() does, then types its stop, and lets it go. Each
--keep adds one file or folder of the session's, with its reason.

It refuses, exit 1, a session it neither drives nor plans, one still working,
capped, erring, full or held by a dialog, one whose own files a scan, lint
or lean holds, and one I still speak to, naming what waits: speaks().
Whose line each is, lib/typist.py keeps.

A refusal over a typed line alone, its report written, keeps the session's
work, and names its route: no word of mine, `/9-stop NN` ends it.

A session gone, its process ended, has no Claude to stop: close keeps
what its folder still holds, and says so. A session stopped already
keeps its conversation alone."""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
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
import stall_alarm  # noqa: E402
import successor # noqa: E402
import ties  # noqa: E402
import transcripts  # noqa: E402
import typist  # noqa: E402
import wake  # noqa: E402
import waves  # noqa: E402
import yes  # noqa: E402

# What close types: the stop.
STOP = "/9-stop now"
# How a refusal over a typed line opens.
TYPED = "I typed into it at"
# Seconds close waits for a typed stop to end its session.
STOPPING = 60
# A finish whose session is not done with its turn yet.
BUSY = ("working", "blocked", "capped", "error", "full")
# My pick, as a prototype page's Send types it: g2/v1, its looks, its note.
PICK = re.compile(r"g\d+/v\d+\b")
# My words asking a drive, and those ending one, which ask none.
ASKS = re.compile(r"(?i)\bdriv(?:e|es|ing)\b")
UNASKS = re.compile(r"(?i)\bstop\s+driving\b")
# A file's sentence opening on that order, never one telling who drives whom.
ORDERED = re.compile(r"(?im)(?:^(?:[\s>*-]|\d+\.\s)*|[.!?:]\s+)(?:please\s+)?(?:partially\s+)?drive\s[^.!?\n]*")
# A session's number in my words: 22 in "drive 22.", never the 1 of C1 or /1-team.
NUMBER = re.compile(r"(?<![\w/.-])(\d{1,2})(?![\w-]|\.\d)")
# A drive's end, as its seat ran it: a release, or a close, naming the session.
ENDS = re.compile(r"successor\.py\s+(?:release\s+\d{1,2}((?:\s+\d{1,2})+)|close\s+(\d{1,2}))")


def asks(words: str, nn: str) -> bool:
    """Whether WORDS ask a drive of session NN, naming it by its number."""
    return bool(ASKS.search(words)) and not UNASKS.search(words) and int(nn) in map(int, NUMBER.findall(words))


def ordered(text: str, nn: str) -> bool:
    """Whether a sentence of TEXT, a file I sent, orders its reader to drive session NN."""
    # A brief also tells who drives whom: only a sentence opening on the order is one.
    return any(asks(m.group(0), nn) for m in ORDERED.finditer(text))


def ended(path: str, nn: str, since: str) -> bool:
    """Whether transcript PATH's seat released, closed or stopped NN since `since`."""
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
    """Whether seat MM's drive of NN sits in a flow's chain, read from the records, never guessed."""
    row = drive.record(mm)
    return (ties.launcher(nn, held) == mm or plans.owners(held).get(nn, ("", ""))[0] == mm
            or registry.driver_of(nn) == mm or successor.drivers(held).get(nn) == mm
            or bool(row.get("chain")) and str(row.get("answers") or row.get("thinker") or "") == nn)


def unasked(mm: str, nn: str, held: dict) -> str:
    """Why seat MM may not take NN, one line, or "" when it is in a chain or my latest words ask it."""
    if chained(mm, nn, held):
        return ""
    path = (held.get(mm) or {}).get("transcript", "")
    got = yes.latest(path)
    if got is None:
        return (f"Refused {nn}: this seat's conversation cannot be read, so my latest words cannot be checked. "
                "Nothing taken.")
    at, words = got
    if not asks(words, nn) and not any(ordered(text, nn) for text in yes.handed(words, at)):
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


def seat(n: str) -> str:
    if not re.fullmatch(r"\d{1,2}", n):
        sys.exit(f"{n}: a seat's number, like 31.")
    return f"{int(n):02d}"


plain = successor.plain


def lines(nn: str, mm: str, since: str) -> list:
    """Each line typed into session NN since `since`, oldest first, as (stamp, words, who typed it)."""
    # Its first line is MM's when MM launched it: the take follows the launch within a second,
    # so the line may share the take's stamp.
    held = registry.entries()
    rec = held.get(nn) or {}
    path = rec.get("transcript", "")
    if not os.path.isfile(path):
        return []
    theirs, out, first = successor.typed_by(mm, nn), [], True
    launched, kept = ties.launcher(nn, held) == mm, typist.into(nn)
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
                or said.startswith((stall_alarm.ALARM, stall_alarm.OLD)):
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


def close(nn: str, mm: str, more: dict | None = None) -> tuple:
    """Seat MM closes session NN, as USAGE says, keeping MORE, {path: reason}: (its lines, exit code)."""
    held = registry.entries()
    kept_rec = successor.taken(mm).get(nn)
    rec = held.get(nn)
    owner = plans.owners(held).get(nn, ("", ""))
    if rec and owner[0] != mm and successor.driven(nn, held) != mm or not rec and kept_rec is None:
        return [f"Refused {nn}: session {mm} does not drive it. Nothing closed."], 1
    if more and os.path.isdir(registry.folder(nn)) and (why := drive.unkept(nn, more)):
        return [f"Refused {nn}: " + "; ".join(why) + ". Nothing closed."], 1
    k = owner[1] if owner[0] == mm else (rec or kept_rec or {}).get("title") or nn
    f = finish.read(nn) if rec else finish.found("stopped")

    def keep() -> str:
        got = drive.keep(mm, k, nn, more)
        return f"Kept {len(got)} file{'s' if len(got) != 1 else ''} in " \
               f"{os.path.relpath(drive.report(mm, k), registry.ROOT)}."

    if f["kind"] in ("gone", "stopped"):
        said = keep()
        successor.release(mm, [nn])
        if f["kind"] == "stopped":
            return [f"Session {nn} stopped already: its conversation alone was left. {said}", f"Released {nn}."], 0
        return [f"Session {nn} is gone: its process ended with no stop. {said} Its seat stays until "
                f"`/9-stop {nn}` ends it.", f"Released {nn}."], 0
    if f["kind"] in BUSY:
        return [f"Refused {nn}: it is still {finish.word(f)}. Nothing closed. Close it again once its turn ends."], 1
    if why := speaks(nn, mm, f):
        out = [f"Refused {nn}: I still speak to session {nn}. " + "; ".join(why) + ". Nothing closed."]
        # A typed line alone holds it, its report written: the refusal keeps its work, and names the route.
        if len(why) == 1 and why[0].startswith(TYPED) and os.path.isfile(os.path.join(registry.folder(nn), follow.REPORT)):
            out.append(f"{keep()} That line is a word of mine → it holds. No word of mine → `/9-stop {nn}` ends it, "
                       f"once you checked its work, and this refusal goes to the session above you and my advisor.")
        return out, 1
    # Saved here first: a hold is read by the closer, never lost in a pane about to close.
    ship, held_it = successor.saved(nn)
    if held_it:
        return [f"Refused {nn}: its files are not all saved. Nothing closed. Session {nn} fixes what holds them; "
                f"then close it again.\n{ship}"], 1
    said = "\n".join(x for x in (ship, keep()) if x)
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


def main_close(number: str, by: str, more: list | None = None) -> None:
    said, code = close(seat(number), seat(by), drive.named(more or []))
    print("\n".join(said))
    sys.exit(code)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, epilog=USAGE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="verb", required=True)
    d = sub.add_parser("due")
    d.add_argument("number")
    d.add_argument("drives", nargs="*")
    h = sub.add_parser("hand")
    h.add_argument("number")
    h.add_argument("--by", required=True)
    h.add_argument("--stuck", action="store_true")
    t = sub.add_parser("take")
    t.add_argument("number")
    t.add_argument("drives", nargs="+")
    t.add_argument("--topic", default="")
    r = sub.add_parser("release")
    r.add_argument("number")
    r.add_argument("drives", nargs="+")
    r.add_argument("--mine", default="")
    c = sub.add_parser("close")
    c.add_argument("number")
    c.add_argument("--by", required=True)
    c.add_argument("--keep", action="append", default=[])
    args = ap.parse_args()

    if args.verb == "close":
        main_close(args.number, args.by, args.keep)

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
        print(f"Your one wait runs: it hears {follow.said(them)} now. Arm nothing." if successor.waits(me)
              else "Your one wait arms itself as your turn ends. Arm nothing.")
        return

    if args.verb == "release":
        me, them = seat(args.number), [seat(n) for n in args.drives]
        if refused := [nn for nn in them if not successor.letgo(me, nn, quote=args.mine)]:
            for nn in refused:
                print(f"Refused {nn}: a full drive lets go only on its close, "
                      f"or on my words asking it, quoted: --mine \"<my words, from my message>\". "
                      f"A point only I rule holds that item alone, never the session. Nothing released.")
            sys.exit(1)
        successor.release(me, them)
        for nn in them:
            print(f"Released {nn}.")
        return

    if args.verb == "hand":
        said = handover.hand(seat(args.number), seat(args.by), args.stuck)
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
            print(f"Drive on {nn}: {pct}%, under {limit}%.")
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
        advisor = (registry.entries().get(me) or {}).get("title", "").endswith("advisor")
        print(f"{'Fresh advisor' if advisor else 'Hand over'}: {pct}%, past {limit}%.")
    else:
        print(f"Drive on: {pct}%, under {limit}%.")


if __name__ == "__main__":
    main()
