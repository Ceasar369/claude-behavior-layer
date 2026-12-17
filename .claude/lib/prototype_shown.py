"""prototype_shown.py — whether a round may stand on my Prototype tab: each drawing read by the check, as it stands now."""
# lib/prototype_check.py opens each drawing and keeps what it read here, with the drawing's digest: a drawing
# edited since is unread again. hooks/prototype-hold.py, for Claude, and tools/outside-stop.py, for the others,
# hold a turn's end on it. A turn held TRIES times takes the round off my tab instead, so nothing loops.

import glob
import hashlib
import json
import os
import re

import prototype_switches
import prototypes
import registry

TRIES = 3
# In checks.json, beside each drawing's count: what each was read as, and how often a turn's end was held.
READ, HELD = "read", "held"

SPEC = re.compile(r"""from\s+["']([^"']+)["']""")
# Vite's own import, which a route's file takes: its path's types belong to its own app.
GLOB = re.compile(r"""import\.meta\.glob\s*(?:<[^()]*>)?\(\s*["']([^"']+)["']""")


def imports(path: str, cut=None) -> set:
    """Each relative import of one file, resolved from its own folder, what CUT matches left out; nothing for a file unread."""
    try:
        with open(path, encoding="utf-8") as h:
            text = h.read()
    except OSError:
        return set()
    text = cut.sub("", text) if cut else text
    return {os.path.normpath(os.path.join(os.path.dirname(path), s))
            for s in SPEC.findall(text) + GLOB.findall(text) if s.startswith(".")}


def drawn(subject: str, g: int, v: str, generation: dict) -> str:
    """The digest of what variation V draws with: its file, each prototype file those import, and the switches its record keeps."""
    left, seen = [os.path.join(prototypes.ROUTES, subject, f"g{g}", f"{v}.tsx")], {"": json.dumps(prototype_switches.allowed(generation))}
    while left:
        path = left.pop()
        if path in seen or not path.startswith(prototypes.ROUTES + os.sep):
            continue
        try:
            with open(path, "rb") as f:
                seen[path] = hashlib.sha256(f.read()).hexdigest()
        except OSError:
            continue
        left += imports(path)
    return hashlib.sha256("".join(f"{p}{d}" for p, d in sorted(seen.items())).encode()).hexdigest()


def kept(home: str) -> dict:
    """What the checks of a subject's drawings kept, beside its generations."""
    return registry.loaded(os.path.join(home, prototypes.CHECKS)) or {}


def keep(home: str, checks: dict) -> None:
    registry.write_whole(os.path.join(home, prototypes.CHECKS), json.dumps(checks) + "\n")


def outdated(generation: dict) -> str:
    """What a record holds of the old shape, and the one shape it takes, or ""."""
    steps = generation.get("steps") if isinstance(generation.get("steps"), list) else []
    old = [f"`{key}`" for key in ("viewers", "data", "paths") if generation.get(key)]
    old += ["steps with no `ways`"] if any(not (isinstance(s, dict) and s.get("ways")) for s in steps) else []
    old += [f"no `{key}`" for key, held in (("who", generation.get("who")), ("steps", steps)) if not held]
    return (f"its record is in the old shape: {', '.join(old)}. One shape holds for every prototype: `who` looks, each with "
            "their `steps`; `steps`, each with its `ways`; a way's `ends`, what fills it, its data sets too. One look of one "
            "thing is one person, one step, one way: .claude/skills/prototype-generation/record.md. Write it so, and check "
            "again.") if old else ""


def unfit(subject: str) -> str:
    """Why SUBJECT's newest round may not be shown, or "": a drawing refused, or never checked as it stands."""
    home = os.path.join(prototypes.APP, subject)
    gens = prototypes.generations(home)
    if not gens or prototypes.winner(subject):
        return ""
    g, path = gens[-1]
    generation, read = registry.loaded(path) or {}, kept(home).get(READ) or {}
    if old := outdated(generation):
        return f"{subject} g{g}: {old}"
    unread, why = [], []
    for v in generation.get("variations") or []:
        if v.get("real") is False:
            continue
        got = read.get(f"g{g}/{v['id']}") or {}
        if got.get("as") != drawn(subject, g, v["id"], generation):
            unread.append(v["id"])
        elif got.get("said"):
            why.append(got["said"])
    if why:
        why.append(prototype_switches.HOW)
    if unread:
        why.insert(0, f"{subject} g{g}, {', '.join(unread)}: never checked as drawn now.")
    return "\n".join(why)


def claimed(claim: str) -> str:
    """The session that took this generation's number, or nothing."""
    try:
        with open(claim) as f:
            return f.read().strip()
    except OSError:
        return ""


def answers_for(nn: str) -> list:
    """Each subject on a Prototype tab session NN holds, or whose newest round it claimed."""
    # An outside AI draws a round on a prototype another session holds: the claim alone names it.
    mine = {prototypes.subject_of(nn)} - {""}
    for claim in glob.glob(os.path.join(prototypes.APP, "*", "g*.claim")):
        if claimed(claim) != nn:
            continue
        home, name = os.path.split(claim)
        gens = prototypes.generations(home)
        if gens and name == f"g{gens[-1][0]}.claim" and prototypes.holders(os.path.basename(home)):
            mine.add(os.path.basename(home))
    return sorted(mine)


def checking(nn: str, subject: str) -> str:
    """The command that checks SUBJECT's newest round, as session NN types it."""
    g = prototypes.generations(os.path.join(prototypes.APP, subject))[-1][0]
    return f"`python3 .claude/tools/prototype.py check {nn} {subject} g{g}`"


def before_shown(nn: str, subject: str) -> str:
    """What session NN does before SUBJECT is shown or kept for later, or "" when its newest round is fit."""
    why = unfit(subject)
    return f"{why}\nRun {checking(nn, subject)}, and do what it says" if why else ""


def holds(nn: str, again: bool) -> str:
    """Why session NN's turn may not end on what it shows me, or ""; AGAIN when its last end was held too."""
    for subject in answers_for(nn):
        home = os.path.join(prototypes.APP, subject)
        why, checks = unfit(subject), kept(home)
        before = checks.pop(HELD, 0)
        if not why:
            if before:
                keep(home, checks)
            continue
        times = (before if again else 0) + 1
        check = checking(nn, subject)
        if times < TRIES:
            keep(home, {**checks, HELD: times})
            return (f"{why}\nNo round shows on my Prototype tab before its check reads it clean. Run {check}, do what it "
                    "says, then end your turn.")
        keep(home, checks)
        for other in prototypes.holders(subject):
            prototypes.release(other)
        return (f"{why}\n{subject} left my Prototype tab: {TRIES} ends of this turn found it so. Its files stay whole. End "
                f"your turn saying so, and why. Once {check} reads it clean, `python3 .claude/tools/prototype.py hold {nn} "
                f"{subject}` shows it again.")
    return ""
