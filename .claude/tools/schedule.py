#!/usr/bin/env python3
"""schedule.py — a launch page the drive fires itself, with no press.

A team's page holds a row for every mission not launched yet, from the
moment its plan is written: plan puts them there, and each names its
mission. One key more schedules the page: the drive fires it as its
missions turn ready.

  {"after": "needs", "rows": [{"mission": "C1", "name": "...", "message": "..."}]}

The page is today's, drawn by launch-page.py. Scheduled, a press there
launches nothing. I change any row until it fires.
Planned pane moves require my Launch press. A fire unschedules that page
and stops, so it can never move an existing session on its own.

  schedule.py plan NN        the needs check, then a row on NN's page for each mission of NN's plan with none
  schedule.py plan SS --from NN
                             the same, for team SS's plan session NN holds before SS launches
  schedule.py fire NN        launch NN's page's ready missions, as many as seats are free, scheduled or not

Plan first runs lib/needs.py's faults(): a fault prints, one line each,
then "Nothing was written.", and exits 1. Otherwise it keeps every row as
it stands, and all I set on it: lib/launch.py's staged(). Run again after
any change of the plan, it adds what is new.

A fire takes the key out, then posts the page's rows to the page's own
take, as my press of Launch does: its ready missions launch, queued by
the team lead, as many as seats are free, with any row naming no mission. The launch then runs in this program,
lib/launch.py's run(), holding the page's lock as a press's own program
does. First each row gets what the page gives
it as it draws, by the one rule in lib/launch.py, fill and settle: its
number, and a place standing in iTerm's layout now. An account, model or
effort it names is kept. One it leaves unnamed is System's at launch. A
number taken by then, or an account past its limit or logged out, gives
way, and its line says so. Rows of missions not ready stay, the page
scheduled again: "after": "needs".

The layout comes from iTerm's API, which answers from inside a session.

A row that never claims its number launches again, once the pane it
opened is closed, three tries in all, as .claude/rules/thinking.md gives
a failing step. One whose session waits at a dialog never launches
again: only my hand answers it, so its pane stays. A row failing three
times, or left at its dialog, stays on the page, failed, as any failed
row does.

The fire waits for every row it launches, then prints one line per row,
each give-way after it. Each mission it launched joins its team lead's
drive, through lib/successor.py's take(), so the lead's one wait hears
it. One another seat already drives is refused, and its line says so. A
row that failed claimed no session, so nothing is taken for it.
It exits lib/drive.py's LAUNCHED once every row
launched, and 1 otherwise. A fire ended by a signal fails the rows still
booting, as a fresh 1100 does, so the page is not left locked.
"""

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import threading

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import drive  # noqa: E402
import finish  # noqa: E402
import iterm  # noqa: E402
import launch  # noqa: E402
import needs  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402

# A row's launches, its first among them: a failing step's tries.
TRIES = finish.TRIES
# What a scheduled page's after key holds once a fire leaves missions on it.
NEEDS = "needs"
# A refusal's last line.
NOTHING = "Nothing was written."


def unschedule(lp, nn: str) -> None:
    """Take the key out of NN's launch.json. Its rows stay as they are."""
    with lp.LOCK:
        try:
            d = lp.whole(nn)
        except lp.Unreadable:
            return
        if lp.AFTER not in d:
            return
        del d[lp.AFTER]
        lp.put(nn, d)


# ---- the fire --------------------------------------------------------------------

def waits(n: str) -> bool:
    """Whether the session booted to claim number N, which never did, waits
    at a dialog. Its boot line asks for N, so its process names it."""
    live = {int(d["pid"]): d for d in registry.claude_records().values()}
    if not live:
        return False
    out = subprocess.run(["/bin/ps", "-ww", "-o", "pid=,args=", "-p", ",".join(map(str, live))],
                         capture_output=True, text=True).stdout
    for line in out.splitlines():
        pid, _, args = line.strip().partition(" ")
        if re.search(rf"/0-session-start {n}\b", args) and live.get(int(pid), {}).get("status") == "waiting":
            return True
    return False


def press(lp, nn: str, rows: list, seen: list) -> str:
    """Post `rows` to the page's own take, as my press of Launch does, then
    wait until each has claimed its number or failed. The page's banner,
    when nothing launched. A row in the file and in `seen`, never posted,
    leaves the file, as a row I delete on the page does."""
    rec = registry.entries().get(nn) or {}
    tree = iterm.tree()
    if not tree:
        return "Nothing launched. iTerm did not answer."
    starter = panes.pane(rec) if rec else ""
    launch.fill(rows, lp.free(nn, rows), launch.home(tree, starter), launch.browsers_named(nn, tree), nn)
    launch.settle(rows, tree, starter)
    banner, before = [""], set(threading.enumerate())
    # The launch runs here, in this program, as a press's runs in its own:
    # lib/launch.py's run.
    lp.take_for(nn, banner, launch.run)({"act": ["launch"], "rows": [json.dumps(rows)], "seen": [json.dumps(seen)]})
    # A browser pane is named on a thread of its own.
    while mine := [t for t in threading.enumerate() if t not in before]:
        for t in mine:
            t.join()
    return banner[0]


def tag(r: dict) -> str:
    """A row's name in a fire's lines: a mission's id, a browser's site, else its number."""
    return (f"browser {r.get('site')}" if launch.browser(r) else str(r["mission"]) if r.get("mission")
            else str(r.get("n")))


def sort(rows: list, left: dict, n: int, lines: dict, kept: list, opened: dict) -> list:
    """Each row's line after try N, as the page left it: launched, kept on
    the page, or failed. Returns the failed rows to launch again, each pane
    they opened closed. After the last try, a failed row keeps its pane."""
    again = []
    for r in rows:
        got = left.get(r["uid"])
        if got is None:
            lines[r["uid"]] = f"{tag(r)} launched" + (f", on try {n}" if n > 1 else "")
        elif not str(got.get("status", "")).startswith("failed"):
            kept.append(got)
            lines[r["uid"]] = f"{tag(r)} not launched"
        elif str(got.get("status", "")).startswith("failed: arrangement"):
            kept.append(got)
            lines[r["uid"]] = f"{tag(r)} {got['status']}"
        elif not launch.browser(got) and waits(got["n"]):
            kept.append(got)
            lines[r["uid"]] = f"{tag(r)} waits at a dialog in its pane, for your hand"
        elif n < TRIES:
            if opened.get(str(r["uid"])):
                iterm.close(opened[str(r["uid"])])
            again.append(got)
        else:
            lines[r["uid"]] = f"{tag(r)} failed {TRIES} times: {str(got.get('status', ''))[len('failed: '):]}"
    return again


def takes(nn: str, missions: list) -> list:
    """Team lead NN takes the session each of its launched MISSIONS became,
    one by one, so a refusal holds back no other. A line for each refused."""
    became = {k: n for n, (lead, k) in plans.owners(registry.entries()).items() if lead == nn}
    out = []
    for k in missions:
        n = became.get(k)
        if not n:
            out.append(f"{k} not taken: no session holds its title yet")
        elif refused := successor.take(nn, [n]):
            out.append(f"{k} not taken: seat {refused[0][1]} already drives session {n}")
    return out


def fire(nn: str, lp=None) -> tuple:
    """Launch session NN's launch page, as my press of Launch does. Each
    row's line, in launch order, and whether every row launched."""
    lp = lp or page.tool("launch-page")
    unschedule(lp, nn)
    # A planned move is applied only by the user's own Launch press.
    if lp.moves(nn):
        return [f"Session {nn}'s planned moves need your press of Launch."], False
    with lp.LOCK:
        rows = lp.load(nn)
    if not rows:
        return [f"Session {nn}'s launch page holds no row."], False
    # The page's go() keeps each pane it opens to itself. Its place is
    # watched, so a pane opened for a row that failed can be closed.
    opened, place = {}, launch.place

    def placed(r, made, windows):
        opened[str(r["uid"])] = place(r, made, windows)
        return opened[str(r["uid"])]

    launch.place = placed
    launch.SAID.clear()
    # Every row is posted, as my press posts them. The page's take launches
    # its ready missions alone: those rows' lines are the fire's.
    fired = lp.takes(nn, rows)
    try:
        said = press(lp, nn, rows, [r["uid"] for r in rows])
        if said:
            return [said], False
        left = {r["uid"]: r for r in lp.read(nn)}
        lines, kept = {}, [r for u, r in left.items() if u not in {s["uid"] for s in fired}]
        again = sort(fired, left, 1, lines, kept, opened)
        for n in range(2, TRIES + 1):
            if not again:
                break
            ids = {str(r["uid"]) for r in again}
            for r in again:
                r.pop("status", None)
                a = r.get("at") or {}
                u = str(a.get("anchor", ""))
                # A row launched, or left at a dialog, keeps its pane: a row
                # hanging off it lands beside that pane again.
                if u.startswith("r:") and u[2:] not in ids and opened.get(u[2:]):
                    r["at"] = {"anchor": f"p:{opened[u[2:]]}", "side": a.get("side", "right")}
            said = press(lp, nn, again, list(left))
            if said:
                for r in again:
                    lines[r["uid"]] = f"{tag(r)} failed, then nothing launched: {said}"
                break
            left = {r["uid"]: r for r in lp.read(nn)}
            again = sort(again, left, n, lines, kept, opened)
        # A take after the first leaves out every row it did not launch.
        # Each comes back, as it stood.
        # Rows of missions not ready wait, the page scheduled again for the drive.
        with lp.LOCK:
            now = lp.load(nn)
            back = [r for r in kept if r["uid"] not in {s["uid"] for s in now}]
            if back:
                lp.save(nn, now + back)
            if any(r.get("mission") for r in now + back):
                lp.put(nn, {**lp.whole(nn), lp.AFTER: NEEDS})
        out = [lines[r["uid"]] + "".join(f"; {w}" for w in launch.SAID.get(r["uid"], [])) for r in fired]
        out += takes(nn, [r["mission"] for r in fired
                          if r.get("mission") and lines[r["uid"]].startswith(f"{tag(r)} launched")])
        return out, all(lines[r["uid"]].startswith(f"{tag(r)} launched") for r in fired)
    finally:
        launch.place = place


def plan(nn: str, by: str = "") -> str:
    """Put a row on NN's launch page for each mission of NN's plan with
    none, as lib/launch.py's staged() gives them. By BY → team NN's plan
    and page as session BY holds them, before NN launches: in BY's
    autonomous-drive/NN/, which the team's take moves into its own folder."""
    folder = (os.path.join(registry.folder(by), "autonomous-drive", nn) if by else registry.folder(nn))
    try:
        with open(os.path.join(folder, plans.PLAN)) as f:
            held = json.load(f)
    except (OSError, ValueError):
        sys.exit(f"No plan stands in {os.path.relpath(folder, registry.ROOT)}/.")
    wrong = needs.faults(held, nn, set() if by else page.tool("needs").seen(nn, held)[0])
    if wrong:
        print("\n".join(wrong + [NOTHING]))
        sys.exit(1)
    file = os.path.join(folder, launch.FILE)
    with launch.LOCK:
        try:
            with open(file) as f:
                d = json.load(f)
        except OSError:
            d = {}
        except ValueError:
            sys.exit(f"{os.path.relpath(file, registry.ROOT)} cannot be read, so nothing was written.")
        rows = [r for r in d.get("rows", []) if isinstance(r, dict)]
        before = len(rows)
        rows = launch.staged(rows, held)
        launch.numbered(rows)
        if rows:
            registry.rewrite(file, json.dumps({**d, "rows": [{k: r[k] for k in launch.KEYS if k in r}
                                                             for r in rows]}, indent=2) + "\n")
        elif os.path.exists(file):
            os.remove(file)
    stages = sorted({launch.stage(r) for r in rows if launch.stage(r)}, key=lambda s: (len(s), s))
    return (f"Session {nn}'s launch page holds {len(rows)} rows, {len(rows) - before:+d}: "
            f"stages {', '.join(stages) or 'none'}.")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="verb", required=True)
    sub.add_parser("fire").add_argument("nn")
    planned = sub.add_parser("plan")
    planned.add_argument("nn")
    planned.add_argument("--from", dest="by", default="")
    args = ap.parse_args()
    nn = f"{int(args.nn):02d}"
    if args.verb == "plan":
        print(plan(nn, f"{int(args.by):02d}" if args.by else ""))
        return
    lp = page.tool("launch-page")

    # A signal can land while this thread holds the page's lock, so another
    # thread fails the rows still booting.
    def cut(*_):
        threading.Thread(target=lambda: (lp.unboot(nn), os._exit(1)), daemon=True).start()

    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, cut)
    lines, every = fire(nn, lp)
    print("\n".join(lines))
    sys.exit(drive.LAUNCHED if every else 1)


if __name__ == "__main__":
    main()
