#!/usr/bin/env python3
"""9-stop.py — the hook behind /9-stop: it ends this session, or the sessions named."""

# The skill's call and `now` are answered here, before its body loads, so they cost no model turn.
# A clarify wave still open is named in the stop's line, so no unanswered item drops unseen.

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import drive  # noqa: E402
import follow  # noqa: E402
import hook  # noqa: E402
import iterm  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import ports  # noqa: E402
import project  # noqa: E402
import registry  # noqa: E402
import shot_path  # noqa: E402
import successor  # noqa: E402
import transcripts  # noqa: E402
import wake  # noqa: E402
import waves  # noqa: E402

TRIGGER = "/9-stop"
WAIT = 60  # seconds Claude has to exit before its own pane closes anyway
GONE = 5  # seconds a named session has to exit before its pane closes anyway
# One line per stop, on how its pane closed, so a pane left open leaves evidence.
LOG = os.path.join(registry.ROOT, ".claude", "state", "9-session-stop", "closes.log")
CLOSE = os.path.join(registry.ROOT, ".claude", "tools", "successor.py")
FIX = os.path.join(registry.ROOT, ".claude", "tools", "fix.py")
BAND = os.path.join(registry.ROOT, ".claude", "tools", "sessions-dashboard.py")
# The files band 00 reads only as it starts, project.json's; "(?!)" matches none.
AT_START = re.compile(rf"(?:{'|'.join(project.AT_START) or '(?!)'})$")


def shells(pid: int) -> list:
    """Every shell the Bash tool started for Claude process PID, and all under each, deepest first."""
    under = {}
    for p, parent, command in wake.table():
        under.setdefault(parent, []).append((p, command))
    found, todo = [], [p for p, command in under.get(pid, []) if wake.TOOL in command]
    while todo:
        p = todo.pop()
        found.append(p)
        todo += [c for c, _ in under.get(p, [])]
    return found[::-1]


def note(number: str, pane: str, what: str) -> None:
    """One line in the log: when, which session, its pane, and what happened."""
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} · {number or 'no number'} · "
                f"pane {pane[:8] or 'none'} · {what}\n")


def after(pid: int, pane: str, number: str) -> None:
    """Once Claude has exited, close its pane. A slow exit is ended, then closed anyway."""
    began = time.time()
    exited = ports.gone([pid], WAIT)
    waited = f"Claude exited in {time.time() - began:.0f}s" if exited else f"Claude still ran at {WAIT}s"
    if not exited:
        # Its /exit can sit unsent behind a busy turn; a closed pane alone left such sessions running.
        ports.end(pid)
        waited += ", ended" if ports.gone([pid], GONE) else ", would not end"
    closed = iterm.close(pane)
    left = pane in (panes.ids() or set())
    note(number, pane, f"{waited} · " + ("pane left open" if left
                                         else "pane closed" if closed else "no pane to close"))


def off_tree(number: str) -> str:
    """One line naming each picture in session NUMBER's walk/ off the ruled tree, or ""; it never holds the stop."""
    try:
        bad = shot_path.stray(registry.folder(number))
    except Exception:
        return ""
    return " Off the picture tree: " + "; ".join(f"{p} ({', '.join(f)})" for p, f in bad) + "." if bad else ""


def itself(event: dict, saved: str = "") -> None:
    """This session's own stop: its seat ended, its shells, then /exit; SAVED is what its save said."""
    session_id = event.get("session_id") or ""
    number = registry.number_of(session_id, registry.entries())
    pid = int((registry.claude_records().get(session_id) or {}).get("pid") or 0)
    kept = len(registry.work(number)) if number else 0
    tests = successor.launched(number) if number else []
    try:
        wave, head, left = waves.open_wave(number) if number else (0, {}, [])
    except Exception:  # a wave that will not read never holds the stop
        wave, head, left = 0, {}, []
    off = off_tree(number) if number else ""
    # A line typed it, mine or its driver's close: whoever drives or follows it lets go before its record does. Their
    # waits read that record, and this stop's line reaches the transcript only once this hook returns.
    if number and hook.answering == "UserPromptSubmit":
        successor.let_go(number)
    stopped, aside = registry.end(number, session_id) if number else ([], "")
    for p in shells(pid) if pid else []:
        if p in (os.getpid(), os.getppid()):
            continue
        try:
            os.kill(p, signal.SIGTERM)
        except OSError:
            ports.end(pid)
    me = panes.me()
    gone = (f" Its {kept} files of work were kept, in {os.path.relpath(aside, registry.ROOT)}." if aside else "")
    gone += f" {running(tests)}" if tests else ""
    gone += off
    if wave:
        gone += (f" Wave {wave} kept, sent and never folded." if head.get("sent")
                 else f" Wave {wave} kept unsent" + (f", unanswered: {'; '.join(left)}." if left else "."))
    # Only a line that exits says "successfully". A pane not found is no stop.
    if not me:
        line = (f"Session {number} stopped its ports.{gone}" if number else "This session holds no number.") + \
            " Its pane was not found, so Claude still runs: type /exit in it."
    elif number:
        line = (f"Session {number} successfully stopped: {', '.join(stopped)}." if stopped
                else f"Session {number} successfully stopped. No port was running.") + f"{gone} Exiting."
    else:
        line = "This session successfully stopped. It held no number. Exiting."
    panes.say(me, "/exit", 2)
    if pid and me:
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "after", str(pid), me, number or ""],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    else:
        note(number, me, "pane left open: " + ("no pane id" if not me else "no Claude pid found"))
    hook.done(line + (f"\n{saved}" if saved else ""), end=True)


def written(nn: str) -> set:
    """Each file git reads changed that holds session NN's own uncommitted lines."""
    status = subprocess.run(["git", "status", "--porcelain", "--no-renames", "--untracked-files=all"],
                            cwd=registry.ROOT, capture_output=True, text=True).stdout.splitlines()
    changed = {line[3:] for line in status if len(line) > 3}
    return transcripts.unsaved(changed, nn, registry.entries().get(nn) or {})


def behind(wrote: set) -> tuple:
    """(The program bringing band 00 up to WROTE, behind the stop, what the stop says of it); ([], "") for none."""
    # node --watch and Vite take every other saved file by themselves, so no stop waits on band 00.
    try:
        started = os.path.getmtime(os.path.join(registry.ROOT, ".claude", "state", "servers", "band-00",
                                                "server.pid"))
    except OSError:
        return [], ""
    late = []
    for f in sorted(wrote):
        full = os.path.join(registry.ROOT, f)
        if os.path.isfile(full) and os.path.getmtime(full) > started:
            late.append(f)
    if once := [f for f in late if AT_START.match(f)]:
        return [sys.executable, BAND, "reband"], f"Band 00 restarts behind it: it reads `{once[0]}` only as it starts."
    if project.LISTS and any(f.startswith("code/") and not f.startswith("code/prototypes/") and ".test." not in f
                             for f in late):
        return ["/bin/zsh", "-lc", project.LISTS], ""
    return [], ""


def copy_ended(nn: str) -> str:
    """Ends session NN's layer copy through fix.py end: "" once gone, else its refusal."""
    # Copies of ended sessions otherwise pile up in my Projects.
    if not nn:
        return ""
    got = subprocess.run([sys.executable, FIX, "end", nn], capture_output=True, text=True)
    said = (got.stdout + got.stderr).strip()
    if got.returncode and "not landed" in said:
        return f"{said} Or drop it on my word. Then /9-stop again."
    return ""


def refuse(line: str) -> None:
    """Refuses the stop, its reason sent to the session itself, so it fixes it and stops again."""
    if hook.answering == "UserPromptSubmit":
        hook.answering = hook.ASIDE
        line = (f"My stop is refused, and nothing stopped. {line} Fix it now, then call the Skill tool with "
                f"`9-stop` again. Refused three times → bring me what still blocks it.")
    hook.done(line)


def running(numbers: list) -> str:
    """The panes this session launched to test or to help, still running."""
    return (f"Its {'pane' if len(numbers) == 1 else 'panes'} {', '.join(numbers)}, launched to test or help, "
            f"still {'runs' if len(numbers) == 1 else 'run'}: `/9-stop {' '.join(numbers)}` ends "
            + ("it." if len(numbers) == 1 else "them."))


def check(event: dict) -> None:
    """Passes my bare stop to the skill's check, naming each pane this session launched, still running."""
    number = registry.number_of(event.get("session_id") or "")
    tests = successor.launched(number) if number else []
    if tests:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                 "additionalContext": running(tests) + " End each first."}}))
    sys.exit(0)


def refused(words: list, mine: str | None) -> str:
    """Why the words end nothing, or "" when each names a session to end."""
    if not mine:
        return "This session holds no number. Run `/0-session` first."
    for word in words:
        if not word.isdigit() or not 1 <= int(word) <= 99:
            return (f"`{word}` is not a session number. A number is 01 to 99. Nothing stopped. "
                    f"To take files first: `/9-stop 22 keep briefs/ waves/`, or `/9-stop 22 keep all`.")
        if f"{int(word):02d}" == mine:
            return f"Session {mine} is this one. `/9-stop` alone stops it."
    return ""


def taking(words: list) -> tuple:
    """The words naming sessions, then what the one session's folder gives first, {path: reason}, or None for none asked."""
    if "keep" not in words:
        return words, None
    at = words.index("keep")
    paths = [w.strip("`").rstrip("/") for w in re.split(r"[\s,]+", " ".join(words[at + 1:])) if w]
    if paths == ["all"] and len(words[:at]) == 1 and words[0].isdigit():
        nn = f"{int(words[0]):02d}"
        paths = sorted({os.path.relpath(f, registry.folder(nn)).split(os.sep)[0] for f in registry.work(nn)})
    return words[:at], dict.fromkeys(paths, "Taken at its stop, as asked.")


def untaken(numbers: list, more: dict) -> str:
    """Why the files a stop names cannot be taken, or ""."""
    if len(numbers) != 1:
        return "A stop takes files from one session at a time. Nothing stopped."
    if not more:
        return f"Nothing to take was named, or session {numbers[0]}'s folder holds no work. Nothing stopped."
    why = drive.unkept(numbers[0], more)
    return f"{'; '.join(why)}. Nothing stopped." if why else ""


def others(numbers: list, mine: str, more: dict | None = None) -> str:
    """Each named session ended, one line each, its finished files saved first, and MORE of its folder."""
    held = registry.entries()
    owned = plans.owners(held)
    lines, pids, shut = [], [], []
    for nn in numbers:
        rec = held.get(nn) or {}
        if not rec and not os.path.isdir(registry.folder(nn)):
            lines.append(f"No folder for {nn}. Nothing ended.")
            continue
        if owned.get(nn, ("", ""))[0] == mine or successor.driven(nn, held) == mine:
            r = subprocess.run([sys.executable, CLOSE, "close", nn, "--by", mine,
                                *(f"--keep={p}: {why}" for p, why in (more or {}).items())], capture_output=True, text=True)
            lines.append((r.stdout + r.stderr).strip() or f"successor.py close printed nothing, exit {r.returncode}.")
            continue
        pid = registry.pid_of(rec) if rec else 0
        said, held_it = successor.saved(nn)
        # With no Claude left, nobody fixes a hold: it ends, and its line says what stays unsaved.
        if held_it and pid:
            lines.append(f"Refused {nn}: its files are not all saved, so it still runs. Session {nn} fixes what "
                         f"holds them; then `/9-stop {nn}` again.\n{said}")
            continue
        k = rec.get("title") or nn
        got = drive.keep(mine, k, nn, more)
        pane = panes.pane(rec) if rec else ""
        # Let go before it ends: a launcher ending its own launch is never woken by it.
        follow.release(mine, [nn])
        if pid:
            ports.end(pid)
        registry.end(nn, rec.get("session_id") or "")
        pids += [pid] if pid else []
        shut += [pane] if pane else []
        lines.append(f"Session {nn} successfully ended. Kept {len(got)} file{'s' if len(got) != 1 else ''} in "
                     f"{os.path.relpath(drive.report(mine, k), registry.ROOT)}." + (f"\n{said}" if said else ""))
    ports.gone(pids, GONE)
    for pane in shut:
        iterm.close(pane)
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=(
        "With no verb, the hook behind /9-stop. /9-stop: this session checks nothing I asked for holds it, "
        "then stops itself. /9-stop now: it stops at once, with no check. /9-stop 22 23: sessions 22 and 23 "
        "end, pane or no pane. /9-stop 22 keep briefs/ waves/: 22's two folders come to this session's reports/ "
        "first; keep all takes its whole folder. Each first commits the files the session wrote, through 8-ship.py own: a hold "
        "refuses the stop, but for now's and a gone session's."))
    ap.add_argument("verb", nargs="?", choices=["after"], help="after PID PANE NN: closes the pane once Claude has gone")
    ap.add_argument("rest", nargs="*")
    cli = ap.parse_args()
    if cli.verb == "after":
        after(int(cli.rest[0]), cli.rest[1], cli.rest[2])
        return
    args = hook.words(TRIGGER)
    words = list(args)
    if not words or words == ["now"]:
        number = registry.number_of(args.event.get("session_id") or "")
        if not words and (held_fix := copy_ended(number)):
            refuse(held_fix)
        if hook.answering == "UserPromptSubmit" and words != ["now"]:
            check(args.event)
        # A plan's mission never restarts band 00: its neighbours still write what it serves.
        mission = number in plans.owners(registry.entries())
        # Read before the save: a file once committed is no longer read as written.
        late, told = behind(written(number)) if number and not words and not mission else ([], "")
        said, held = successor.saved(number) if number else ("", False)
        if held and not words:
            refuse(f"A stop saves this session's files first, and not all of them are saved.\n{said}\n"
                   "Fix what it names. Then /9-stop again.")
        if late:
            os.makedirs(os.path.dirname(LOG), exist_ok=True)
            with open(LOG, "a") as f:
                subprocess.Popen(late, cwd=registry.ROOT, stdin=subprocess.DEVNULL, stdout=f, stderr=f,
                                 start_new_session=True)
        itself(args.event, "\n".join(x for x in (said, told) if x))
        return
    mine = registry.number_of(args.event.get("session_id") or "")
    words, more = taking(words)
    if why := refused(words, mine):
        hook.done(why)
    numbers = [f"{int(w):02d}" for w in words]
    if more is not None and (why := untaken(numbers, more)):
        hook.done(why)
    hook.done(others(numbers, mine, more))


if __name__ == "__main__":
    main()
