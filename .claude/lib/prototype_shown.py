"""prototype_shown.py — whether a round may stand on my Prototypes page: each drawing read by the check, as it stands now."""
# lib/prototype_check.py opens each drawing and keeps what it read here, with the drawing's digest: a drawing
# edited since is unread again.

import glob
import hashlib
import json
import os
import re

import prototype_switches
import prototypes
import registry
import shot_path

# I judge a drawing on these at most: what I see first and what changed, on my Mac and my phone. A fault adds its own.
PICTURES = 4
# In checks.json, beside each drawing's count, what each was read as.
READ = "read"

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
    """The digest of what variation V draws with: its file, each prototype file those import, and what its record answers for."""
    answers = [generation[k] for k in ("notes", "asked") if generation.get(k)]
    left = [os.path.join(prototypes.ROUTES, subject, f"g{g}", f"{v}.tsx")]
    seen = {"": json.dumps(prototype_switches.allowed(generation)) + (json.dumps(answers) if answers else "")}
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
    if unread:
        why.insert(0, f"{subject} g{g}, {', '.join(unread)}: never checked as drawn now.")
    return "\n".join(why)


def crowded(nn: str, subject: str, g: int) -> str:
    """Which drawing of round G holds, in session NN's folder, more pictures than I judge it on, or ""."""
    for home in sorted(glob.glob(os.path.join(registry.folder(nn), shot_path.WALK, "prototype", subject, f"g{g}-v*"))):
        plain = sorted(n for n in os.listdir(home) if n.endswith(".png") and "-fault-" not in n)
        if len(plain) > PICTURES:
            return (f"{subject} g{g}/{home.rsplit('-', 1)[-1]} holds {len(plain)} pictures no fault explains, four at most: "
                    f"{', '.join(plain)}, in {os.path.relpath(home, registry.ROOT)}. The check takes them alone. Delete each one "
                    "you took, then go on.")
    return ""


def checking(nn: str, subject: str) -> str:
    """The command that checks SUBJECT's newest round, as session NN types it."""
    g = prototypes.generations(os.path.join(prototypes.APP, subject))[-1][0]
    return f"`python3 .claude/tools/prototype.py check {nn} {subject} g{g}`"


def before_shown(nn: str, subject: str) -> str:
    """What session NN does before SUBJECT is shown or kept for later, or "" when its newest round is fit."""
    why = unfit(subject)
    return f"{why}\nRun {checking(nn, subject)}, and do what it says" if why else ""
