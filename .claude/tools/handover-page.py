#!/usr/bin/env python3
"""handover-page.py — the page that hands a session over, drawn by 1100 at /p/handover/NN."""

import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import accounts  # noqa: E402
import advising  # noqa: E402
import context  # noqa: E402
import drive  # noqa: E402
import finish  # noqa: E402
import handover  # noqa: E402
import launch  # noqa: E402
import live  # noqa: E402
import models  # noqa: E402
import page  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import successor  # noqa: E402
import transcripts  # noqa: E402
import typist  # noqa: E402

launcher = page.tool("launch-page")

# Hand over's word while each step runs.
PRESSED = {"saving": "Saving…", "launching": "Launching…", "done": "Handed over"}
WORKING = "Working. Hand over opens once its turn ends."
# Stand-in: the shade of a kept model no pill offers, as opus, a name
# --model takes.
KEPT = "#8a7fb0"


def model_pills(kept: dict) -> list:
    """The launch page's model pills, and one more for a kept model none offers."""
    have, offered = kept.get("model", ""), launcher.offered()
    return offered + ([(have, models.name(have), KEPT)] if have and have not in
                      [v for v, _, _ in offered] else [])


# ---- the press ----------------------------------------------------------------

def take(nn: str, form: dict) -> str:
    """Hand over, pressed: refused in one sentence if it would type into the wrong place, else it starts."""
    get = lambda k: (form.get(k) or [""])[0]
    pick = {"account": get("account"), "model": get("model"), "effort": get("effort")}
    offered = lambda pills: [v for v, _, _ in pills]
    if (pick["account"] not in ["", handover.NEXT, *offered(launcher.ACCOUNTS)]
            or pick["model"] not in ["", handover.SYSTEM, *offered(model_pills(handover.carried(nn)))]
            or pick["effort"] not in ["", handover.SYSTEM, *offered(launcher.EFFORTS)]):
        return "Pick an account, a model and an effort from the pills. Nothing was typed."
    if handover.progress(nn).get("step") in PRESSED:
        return f"A handover of session {nn} is already under way. Nothing was typed."
    why, mine, pane = page.typable(nn, handover.SAFE)
    if why:
        return why
    since = context.crossed(mine.get("transcript", ""), context.threshold())
    handover.note(nn, step="saving", since=since)
    spawn([*PRESS, nn, pane, str(since), pick["account"], pick["model"], pick["effort"]])
    return ""


# The press runs as a program of its own, so it keeps running while 1100
# restarts: this file's press verb, the pane and the picks after it.
PRESS = [sys.executable, os.path.abspath(__file__), "press"]


def spawn(argv: list) -> None:
    """One program started on its own, outliving whoever started it."""
    subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True, cwd=registry.ROOT)


def pressing(nn: str, pane: str, since: int, pick: dict) -> None:
    """The press, in its own program."""
    # Its first step names this program, so the page reads it as running while 1100 is down.
    # A press that raises says so, rather than reading as cut short.
    handover.note(nn, step="saving", since=since)
    try:
        handover.press(nn, registry.entries().get(nn) or {}, pane, pick, since)
    except Exception as e:
        handover.note(nn, step="failed", said=f"The press failed: {type(e).__name__}: {e}. Nothing more was typed.")


def pressed(nn: str, form: dict) -> str:
    """A press on the page; a post naming no act hands nothing over."""
    if (form.get("act") or [""])[0] != "handover":
        return "This page takes no such press. Nothing was typed."
    return take(nn, form)


# Seconds since my last line in a session before it hands itself over.
PAUSE = 10 * 60


def unpressed() -> list:
    """One look of 1100's: each full seat nobody drives is handed over with no press of mine; those begun."""
    # A seat that drives hands itself over between two wakes, as team-drive rules, and an advisor never does.
    # A press that failed waits for mine, so nothing is typed there again and again.
    held, running, out = registry.entries(), registry.claude_records(), []
    since = time.strftime(transcripts.STAMP, time.localtime(time.time() - PAUSE))
    for nn, mine in held.items():
        if (handover.progress(nn) or not waiting(nn, mine, running, context.threshold()) or successor.driving(nn, held)
                or advising.seated(mine.get("title", "")) or drive.held(plans.owners(held).get(nn, (nn,))[0])
                or page.live_state(running.get(mine.get("session_id")), mine)[0] not in ("idle", "awaiting")
                or finish.read(nn)["kind"] == "done" or typist.mine_since(nn, transcripts.of(mine), since)):
            continue
        if not take(nn, {}):
            out.append(nn)
    return out


# ---- what waits -----------------------------------------------------------------

def waiting(nn: str, mine: dict, running: dict, limit: int):
    """Whether seat NN's page waits on me, as (label, since), or None."""
    # It waits while its session's context is at or past `limit`, and while its press runs,
    # until the pause after Handed over. A driven session has none, though a running press still shows.
    press = handover.progress(nn)
    if press.get("step") in PRESSED:
        return PRESSED[press["step"]], press.get("since", 0)
    pct = context.percent(mine, running)
    if pct is None or pct < limit or successor.driven(nn):
        return None
    return f"{pct}%, past {limit}%", context.crossed(mine.get("transcript", ""), limit)


def world(nn: str) -> dict:
    """Everything the page draws for seat NN."""
    held, running = registry.entries(), registry.claude_records()
    mine = held.get(nn) or {}
    rec = running.get(mine.get("session_id"))
    # No account kept: my account rule's, as the press itself takes it, else the order's next.
    kept, system = handover.carried(nn), launch.default()
    if by := accounts.ruled(*(kept.get(k) or system[k] for k in ("model", "effort"))):
        kept = {"account": by, **kept}
    return {"nn": nn, "tag": plans.label(nn, plans.owners(held)),
            "ctx": context.percent(mine, running), "threshold": context.threshold(),
            "live": page.word(rec),
            "press": handover.progress(nn), "order": accounts.read(), "fallback": accounts.FALLBACK,
            "kept": kept, "system": system}


# ---- the page -------------------------------------------------------------------

# The launch page's own look draws the pills and their row. This adds the
# meter, and the line that says each step.
CSS = "<style>\n" + page.shared("handover.css") + "</style>"


def say(d: dict, busy: bool) -> str:
    """The line under the pills."""
    press = d["press"]
    step = press.get("step", "")
    if step == "saving":
        return f"Session {d['nn']} writes its report first."
    if step == "launching":
        return f"Typed <code>{page.esc(press.get('typed', ''))}</code>. Saving, then launching."
    if step == "done":
        return f"Seat {d['nn']} holds a fresh session now. Its old pane closed."
    if step == "failed":
        return page.esc(press.get("said", ""))
    return WORKING if busy else ""


def draw(d: dict, watch: str) -> str:
    """The page, from what world() reads; `watch` is live.watch()'s and opens the body."""
    nn, step, ctx, limit = d["nn"], d["press"].get("step", ""), d["ctx"], d["threshold"]
    hot = ctx is not None and ctx >= limit
    if step not in PRESSED and not hot:
        return page.render(f"{nn}-handover", [("", watch + page.blank("No handover waits") + scripts({}))],
                           page.head("handover", d["tag"]), refresh=0)
    off = " disabled" if step in PRESSED else ""
    busy = not off and d["live"] in ("working", "queued")
    tip = WORKING if busy else f"Types {handover.RESUME_LINE} {nn} with these settings into {nn}'s pane."
    sent = ' class="sent"' if step == "done" else ""
    go = (f'<button id="go"{sent}{" disabled" if off or busy else ""} '
          f'title="{page.esc(tip)}">{page.icon("check", 13) if step == "done" else ""}'
          f'{PRESSED.get(step, "Hand over")}</button>')
    heat = " hot" if hot else ""
    gauge = (f'<div class="gauge"><span class="meter"><span class="fill{heat}" style="width:{ctx or 0}%"></span>'
             f'<span class="tick" style="left:{limit}%"></span><span class="mark" style="left:{limit}%">{limit}%</span>'
             f'</span><span class="pct{heat}">{"–" if ctx is None else f"{ctx}%"}</span></div>')
    o, kept = d["order"], d["kept"]
    turn = o["order"][o["next"]] if o["order"] else d["fallback"]
    # The launch page's own pills. System's own value, now, rides as next
    # or system. Each group pre-picks what the successor launches on: a
    # kept value, else System's. The script marks a pick the address holds.
    now = {"account": turn, "model": d["system"]["model"], "effort": d["system"]["effort"]}
    own = {"account": handover.NEXT, "model": handover.SYSTEM, "effort": handover.SYSTEM}
    pre = {k: kept[k] if kept.get(k) and kept[k] != now[k] else own[k] for k in own}
    groups = [("account", "acct", launcher.ACCOUNTS), ("model", "model", model_pills(kept)),
              ("effort", "effort", launcher.EFFORTS)]
    row = ('<div class="row"><div class="line">' + "".join(
        f'<span class="grp"><span class="lbl {cls}">{k}</span>'
        + launcher.pills(k, [(own[k] if v == now[k] else v, label, shade) for v, label, shade in opts], pre[k], off)
        + '</span>' for k, cls, opts in groups) + '</div></div>')
    line = say(d, busy)
    part = (f'<div class="hp"><h2>Over the limit</h2>{gauge}<h2>Its successor</h2>{row}'
            f'<p class="say" id="say"{"" if line else " hidden"}>{line}</p></div>')
    body = watch + launcher.CSS + CSS + part + scripts(pre)
    return page.render(f"{nn}-handover", [("", body)],
                       page.head("handover", d["tag"], "", f'<span class="group">{go}</span>'), refresh=0)


def data(pre: dict) -> str:
    return json.dumps(pre).replace("</", "<\\/")


# ---- the page on the contract ----------------------------------------------------
#
# 1100 draws the page, and lib/live.py puts each change in place. Its own
# script, .claude/pages/scripts/handover.js, keeps my picks in the address, and
# sends Hand over, naming its act.

def scripts(pre: dict) -> str:
    """The page's scripts on the contract, its pre-picks beside them as data."""
    return (page.TABS + f'<script type="application/json" id="picks">{data(pre)}</script>\n'
            f'<script src="{live.src("handover.js")}"></script>\n')


def drawn(nn: str) -> str:
    """Seat NN's page on the contract."""
    mine = (registry.entries().get(nn) or {}).get("session_id", "")
    return draw(world(nn), watch=live.watch(mine))


def files(nn: str) -> list:
    """Every file whose write can move seat NN's page; a file that may come later is named by its folder."""
    own = registry.folder(nn)
    out = registry.watched([nn]) + [handover.path(nn), os.path.join(own, handover.RESUME),
                                    os.path.join(own, launch.NAMED), successor.path(nn)]
    mine = registry.entries().get(nn) or {}
    if mine.get("transcript"):
        out.append(mine["transcript"])
    for f in (context.FILE, accounts.FILE, accounts.RULE, accounts.MODEL, accounts.EFFORT, models.FILE):
        out += [os.path.dirname(f), f]
    for n in registry.entries():
        out += [os.path.join(registry.folder(n), registry.RECORD), os.path.join(registry.folder(n), plans.PLAN)]
    return list(dict.fromkeys(out))


def alive() -> tuple:
    """Each seat whose press runs, by its program alone."""
    # A press whose program ended writes nothing, yet the page reads it as failed.
    return tuple(nn for nn in sorted(registry.listing(registry.WORK))
                 if os.path.isfile(handover.path(nn)) and handover.progress(nn).get("step") in PRESSED)


# The page's contract, lib/live.py's: its address, its draw, its files, its
# look, and its take, which names its act.
LIVE = live.Page(serve.address("handover", r"(\d{2})"), drawn, files=files, looks=(alive,), take=pressed)


# ---- System's part ----------------------------------------------------------------

# A card in System's look. .claude/pages/scripts/system.js sends each
# save, and nothing reloads.
SYSTEM = r"""<div class="grp"><div class="lbl">Threshold</div>
<form class="set" id="limit"><span class="lbl">Handover</span><input id="threshold" value="%LEVEL%" inputmode="numeric" autocomplete="off"
  aria-label="The context a session ends its turn and hands over at"><span class="dim">%</span><button class="btn go">Save</button></form>
</div>
"""


def system_part() -> str:
    """System's part: the threshold, and a box to set it."""
    return SYSTEM.replace("%LEVEL%", str(context.threshold()))


def main() -> None:
    ap = argparse.ArgumentParser(
        description="1100 imports this file; run directly, it is only the press Hand over starts, as its own program.",
        epilog="  handover-page.py press NN PANE SINCE ACCOUNT MODEL EFFORT\n"
               "                                  the press Hand over starts, as its own program",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="verb", required=True)
    run = sub.add_parser("press")
    for name in ("nn", "pane", "since", "account", "model", "effort"):
        run.add_argument(name)
    args = ap.parse_args()
    pressing(args.nn, args.pane, int(args.since or 0),
             {"account": args.account, "model": args.model, "effort": args.effort})


if __name__ == "__main__":
    main()
