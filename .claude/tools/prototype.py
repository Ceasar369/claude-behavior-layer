#!/usr/bin/env python3
"""prototype.py — the subject a session holds, and the end of a subject."""

import argparse
import colorsys
import glob
import json
import math
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import heavy  # noqa: E402
import ports  # noqa: E402
import prototype_asked  # noqa: E402
import prototype_start  # noqa: E402
import registry  # noqa: E402
from flow_charts import happens  # noqa: E402
from flow_paths import walk  # noqa: E402
from prototype_shown import before_shown  # noqa: E402
from prototypes import (APP, BUILDER, CHECKS, LOCKED, NO_APP, NOTES, PORT, ROUTES, STAMP, SUBJECT, TAKEN, builder,  # noqa: E402
                        generations, hold, looks, mark, on_hub, release, remove, stamp, stamped, subject_of, winner)

PICK = re.compile(r"g(\d+)/(v\d+)")
VARIATION = re.compile(r"v\d+\.tsx")
LOOKS = re.compile(r"\d+(?:\.\d+)?(?:,\d+(?:\.\d+)?)*")


def claim(subject: str, seat: str = "") -> int:
    """The next generation's number, taken for one writer alone, SEAT when 1100 takes it for another."""
    # g<N>.claim is created only if absent, so two writers at once, Claude and an outside AI, never take one
    # number: the second finds the first's claim and takes the next.
    home = os.path.join(APP, subject)
    os.makedirs(home, exist_ok=True)
    taken = [int(m.group(1)) for f in os.listdir(home) if (m := re.fullmatch(r"g(\d+)\.(?:json|claim)", f))]
    n = max(taken, default=0) + 1
    while True:
        try:
            with open(os.path.join(home, f"g{n}.claim"), "x") as f:
                f.write(seat or os.environ.get("LAYER_SESSION", ""))
            return n
        except FileExistsError:
            n += 1


def named(subject: str) -> str:
    if not SUBJECT.fullmatch(subject) or subject in TAKEN:
        sys.exit(f"{subject!r} is not a subject name. One to three words, kebab-case.")
    return subject


def keep_looks(winner: dict, v: str, named: str) -> str:
    """Keep one look in each group of the winner and drop the rest; the losing looks, as words, or exits with why."""
    # A look with no group stays. A kept look no longer competes, so it loses its group.
    groups, shown = looks(winner)
    numbers = {g: [str(l["n"]) for l in ls] for g, ls in groups.items()}
    if not groups:
        if named:
            sys.exit(f"{v} holds no groups. Lock it in whole, with no --looks.")
        return ""
    if not LOOKS.fullmatch(named):
        sys.exit(f"{v} holds groups {', '.join(groups)}. Name one look in each: --looks 1,4.")
    chosen = {}
    for n in named.split(","):
        home = [g for g, ns in numbers.items() if n in ns]
        if not home:
            sys.exit(f"{v} holds no look {n} in a group. A look with no group is never picked.")
        if home[0] in chosen:
            sys.exit(f"Group {home[0]} takes one look. {chosen[home[0]]} and {n} compete.")
        chosen[home[0]] = n
    for g in groups:
        if g not in chosen:
            sys.exit(f"Group {g} is still open. Name its look, or make the next generation.")
    lost = [str(l["n"]) for ls in groups.values() for l in ls if str(l["n"]) not in chosen.values()]
    kept = [l for l in winner["looks"] if isinstance(l, dict) and l.get("n") not in (None, "")
            and (not l.get("group") or str(l["n"]) in chosen.values())]
    winner["looks"] = [{k: x for k, x in l.items() if k != "group"} for l in kept]
    return ", ".join(lost)


def lock_in(subject: str, pick: str, looks: str = "") -> str:
    """Keep one variation, marked as the winner; every other variation and generation goes."""
    # A helper, named with a leading "-", stays: the winner may import it. So does a file its generation
    # shares, like the page a flow's frame draws: the winner reads it, and a later prototype copies it.
    # A variation with groups keeps one look in each; the others leave its record, and the session cuts
    # them from its route. The session that made it, its stamp, becomes its builder.
    m = PICK.fullmatch(pick)
    if not m:
        sys.exit(f"{pick!r} names no variation. Write it as g2/v3.")
    g, v = int(m.group(1)), m.group(2)
    home, routes = os.path.join(APP, subject), os.path.join(ROUTES, subject)
    kept = os.path.join(home, f"g{g}.json")
    try:
        with open(kept) as f:
            gen = json.load(f)
    except OSError:
        sys.exit(f"{subject} holds no generation {g}.")
    winner = [x for x in gen["variations"] if x["id"] == v]
    if not winner:
        sys.exit(f"{subject} g{g} holds no {v}.")
    lost = keep_looks(winner[0], v, looks)
    gone = 0
    for path in glob.glob(os.path.join(home, "g*.json")):
        if path != kept:
            os.remove(path)
            gone += 1
    for path in glob.glob(os.path.join(home, "kept", "g*")):
        if os.path.basename(path) != f"g{g}":
            shutil.rmtree(path)
    gen["variations"] = winner
    gen[LOCKED] = True
    with open(kept, "w") as f:
        json.dump(gen, f, indent=2, ensure_ascii=False)
        f.write("\n")
    keep = os.path.join(routes, f"g{g}", f"{v}.tsx")
    dropped = 0
    for path in glob.glob(os.path.join(routes, "**", "*"), recursive=True):
        helper = any(part.startswith("-") for part in os.path.relpath(path, routes).split(os.sep))
        shared = os.path.dirname(path) == os.path.dirname(keep) and not VARIATION.fullmatch(os.path.basename(path))
        if os.path.isfile(path) and path != keep and not helper and not shared:
            os.remove(path)
            dropped += 1
    for d in sorted(glob.glob(os.path.join(routes, "**"), recursive=True), reverse=True):
        if os.path.isdir(d) and not os.listdir(d):
            os.rmdir(d)
    many = lambda n, word: f"{n} other {word}{'' if n == 1 else 's'}"
    cut = ""
    if lost:
        many_lost = "," in lost
        cut = (f" {'Looks' if many_lost else 'Look'} {lost} left its record. "
               f"Cut {'them' if many_lost else 'it'} from its route.")
    maker = stamped(subject)[0]
    built = (f" Session {maker} builds it." if maker and mark(subject, maker)
             else " No session is on record as its maker, so it has no builder: name one.")
    return (f"Locked in {subject} g{g}/{v}. {many(dropped, 'variation')} and "
            f"{many(gone, 'generation')} deleted.{cut} Then check it whole, once: prototype.py check NN {subject} g{g}.{built}")


def copy(old: str, new: str, source: str = "") -> str:
    """Start subject NEW from OLD's winner, or the generation SOURCE names, whole, as NEW's g1/v1."""
    # A copy, never an import: OLD's files go once its real version is built.
    # SOURCE lets a later prototype start once the steps it rests on are settled, before OLD's lock.
    pick = source or winner(old)
    if not pick:
        sys.exit(f"{old} holds no winner. Lock one in first, or name its settled generation: --from g5/v1.")
    if not PICK.fullmatch(pick) or not os.path.isfile(os.path.join(ROUTES, old, *pick.split("/")) + ".tsx"):
        sys.exit(f"{old} holds no {pick}.")
    if os.path.exists(os.path.join(APP, new)) or os.path.exists(os.path.join(ROUTES, new)):
        sys.exit(f"{new} already exists. Name a new subject.")
    g, v = PICK.fullmatch(pick).groups()
    kept = os.path.join("kept", "")
    if "looks" in (registry.loaded(os.path.join(APP, old, kept, f"g{g}", f"{v}.json")) or {}):
        sys.exit(f"{old} {pick} is my real site, kept whole: nothing is copied. Keep {new} from the site itself, prototype.py site.")
    own = {STAMP, BUILDER, CHECKS, NOTES, prototype_asked.ASK}

    def renamed(text: str) -> str:
        text = re.sub(rf"/{re.escape(old)}/g{g}/{v}\b", f"/{new}/g1/v1", text)
        text = re.sub(rf"/{re.escape(old)}/g{g}/", f"/{new}/g1/", text)
        return re.sub(rf"/{re.escape(old)}/", f"/{new}/", text)

    os.makedirs(os.path.join(APP, new))
    for top, to, home in ((os.path.join(APP, old), os.path.join(APP, new), True),
                          (os.path.join(ROUTES, old), os.path.join(ROUTES, new), False)):
        for path in glob.glob(os.path.join(top, "**", "*"), recursive=True):
            rel = os.path.relpath(path, top)
            if not os.path.isfile(path) or (home and (rel in own or rel.startswith(kept) or re.fullmatch(r"g\d+\.(?:json|claim)", rel))):
                continue
            parts = rel.split(os.sep)
            if parts[0] == f"g{g}":
                parts[0] = "g1"
                if parts[-1] == f"{v}.tsx":
                    parts[-1] = "v1.tsx"
            dest = os.path.join(to, *parts)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            try:
                with open(path) as f:
                    text = f.read()
            except UnicodeDecodeError:
                shutil.copyfile(path, dest)
                continue
            with open(dest, "w") as f:
                f.write(renamed(text))
    with open(os.path.join(APP, old, f"g{g}.json")) as f:
        gen = json.load(f)
    gen.pop(LOCKED, None)
    # Nothing is changed yet: its check walks each happy path alone.
    gen.update(subject=new, generation=1, unknowns=[], changed=[])
    first = {k: x for k, x in gen["variations"][0].items() if k != "answers"}
    gen["variations"] = [{**first, "id": "v1", "route": f"/{new}/g1/v1", "from": "", "direction": f"From {old}"}]
    with open(os.path.join(APP, new, "g1.json"), "w") as f:
        json.dump(gen, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return f"{new} starts from {old} {pick}, as its g1/v1."


def size(subject: str) -> str:
    """Each person's walk in SUBJECT's newest record, counted."""
    gens = generations(os.path.join(APP, subject))
    if not gens:
        return f"{subject} holds no generation yet: no counts."
    n, path = gens[-1]
    walked = walk(registry.loaded(path) or {})
    if not walked:
        return f"g{n} names nobody who walks: no counts."
    many = lambda k, word: f"{k} {word}{'' if k == 1 else 's'}"
    lines = [f"g{n}"]
    for person, steps in walked.items():
        ways = [w for s in steps for w in s["ways"]]
        ends = [e for w in ways for e in w["ends"]]
        drawn = sum(e["drawn"] for e in ends)
        lines.append(f"{person}: {many(len(steps), 'step')}, {many(len(ways), 'way')}, "
                     f"{many(drawn, 'outcome')} drawn, {len(ends) - drawn} not drawn")
    return "\n".join(lines)


# ---------- The look check: a variation's own styles against tokens.css ----------

TOKENS = os.path.join(registry.ROOT, "code", "tokens", "tokens.css")
# How far a stored value may sit from a typed one and still be named as its fix.
NEAR_PX, NEAR_COLOUR = 2, 16
HEX = r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b"
COLOUR = re.compile(rf"{HEX}|(?:rgba?|hsla?)\((?:(?!var\()[^)])*\)")
PX = re.compile(r"(-?\d*\.?\d+)px")
PROP = re.compile(r"(?<![\w$.-])([a-zA-Z]+(?:-[a-z]+)*)\s*:\s*")
SPACING = re.compile(r"(?:padding|margin|inset)(?:-[a-z-]+)?|(?:row-|column-|grid-)?gap|(?:min-|max-)?(?:width|height)"
                     r"|top|right|bottom|left|flex-basis|border-spacing")
RADIUS = re.compile(r"border(?:-[a-z]+)*-radius")


def my_look() -> dict:
    """tokens.css's light set, read live: colours, type sizes, radii and the spacing unit."""
    with open(TOKENS) as f:
        css = re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)
    light = css[css.index(":root {"):css.index("@media screen")] if "@media screen" in css else css
    mine = {"colours": [], "types": [], "radii": [], "space": 4.0}
    for name, value in re.findall(r"--([a-z0-9-]+):\s*([^;]+);", light):
        value = value.strip()
        px = re.match(r"(\d*\.?\d+)px\b", value)
        if re.fullmatch(HEX, value):
            mine["colours"].append((name, colour_rgb(value)))
        elif name.startswith("type-") and px:
            mine["types"].append((name, float(px.group(1))))
        elif re.fullmatch(r"radius(?:-[a-z]+)?", name) and px:
            mine["radii"].append((name, float(px.group(1))))
        elif name == "space" and px:
            mine["space"] = float(px.group(1))
    return mine


def colour_rgb(text: str):
    """A typed colour as (r, g, b), or nothing when unreadable or see-through."""
    # No stored colour stands for a transparent one.
    if text.startswith("#"):
        h = text[1:]
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if h[6:].lower() in ("", "ff") else None
    nums = re.findall(r"-?\d*\.?\d+", text.split("(", 1)[1])
    try:
        if len(nums) > 3 and float(nums[3]) < 1:
            return None
        if text.startswith("rgb"):
            return tuple(float(n) for n in nums[:3])
        h, s, l = float(nums[0]) / 360, float(nums[1]) / 100, float(nums[2]) / 100
        return tuple(round(c * 255) for c in colorsys.hls_to_rgb(h, l, s))
    except (IndexError, ValueError):
        return None


def stored_px(typed: float, stored: list, label) -> str:
    """The stored values nearest a typed size, as words, or "none" past NEAR_PX."""
    gap = min((abs(typed - px) for _, px in stored), default=None)
    near = [label(name, px) for name, px in stored if gap is not None and gap <= NEAR_PX
            and abs(abs(typed - px) - gap) < 1e-9]
    return " or ".join(near) or "none"


def spaced(typed: float, unit: float) -> str:
    """The multiples of the unit nearest a typed measure, as calc() words."""
    low = int(abs(typed) // unit)
    gaps = {n: abs(abs(typed) - n * unit) for n in (low, low + 1)}
    near = [n for n in gaps if gaps[n] == min(gaps.values())]
    sign = -1 if typed < 0 else 1
    return " or ".join("0" if not n else f"calc(var(--space) * {sign * n})" for n in near)


def uncommented(text: str) -> list:
    """The file's lines with every comment blanked, so a line keeps its number."""
    out, block = [], False
    for line in text.splitlines():
        kept, i = "", 0
        while i < len(line):
            if block:
                end = line.find("*/", i)
                block, i = (False, end + 2) if end >= 0 else (True, len(line))
            elif line.startswith("/*", i):
                block, i = True, i + 2
            elif line.startswith("//", i) and (i == 0 or line[i - 1] != ":"):
                break
            else:
                kept, i = kept + line[i], i + 1
        out.append(kept)
    return out


def declarations(line: str):
    """Each style on a line, a CSS declaration or an inline style's key, as (property in kebab-case, its value)."""
    for m in PROP.finditer(line):
        prop = re.sub(r"(?<=[a-z])([A-Z])", r"-\1", m.group(1)).lower()
        rest = line[m.end():]
        if rest[:1] in ("\"", "'", "`"):
            end = rest.find(rest[0], 1)
            yield prop, rest[1:end if end > 0 else len(rest)]
        # React reads a bare number as px.
        elif bare := re.match(r"(-?\d*\.?\d+)\s*(?:[,}]|$)", rest):
            yield prop, bare.group(1) + "px"
        else:
            yield prop, re.split(r",\s*(?=[A-Za-z-]+\s*:)", re.match(r"[^;}]*", rest).group())[0]


def checked(line: str, mine: dict):
    """Each value on a line outside my look, as (value, nearest stored value)."""
    # A media query's breakpoint is no measure of the design, so it is skipped.
    for prop, value in declarations(re.sub(r"@(?:media|container|supports)[^{]*", "", line)):
        if re.fullmatch(r"(?:border|outline|background)(?:-[a-z]+)*|(?:text-|box-)?shadow|color|fill|stroke"
                        r"|caret-color|accent-color|text-decoration(?:-color)?|filter|column-rule", prop) \
                and not RADIUS.fullmatch(prop):
            for typed in COLOUR.findall(value):
                rgb = colour_rgb(typed)
                dist = [(math.dist(rgb, c), n) for n, c in mine["colours"]] if rgb else []
                fit = min(dist, default=(NEAR_COLOUR + 1, ""))
                yield typed, f"var(--{fit[1]})" if fit[0] <= NEAR_COLOUR else "none"
        if prop == "font-size" or prop == "font":
            if first := PX.search(value):
                px = float(first.group(1))
                if all(px != s for _, s in mine["types"]):
                    yield first.group(0), stored_px(px, mine["types"], lambda n, s: f"var(--{n})")
        elif RADIUS.fullmatch(prop):
            for m in PX.finditer(value):
                px = float(m.group(1))
                if px and all(px != s for _, s in mine["radii"]):
                    yield m.group(0), stored_px(px, mine["radii"], lambda n, s: f"var(--{n})")
        elif SPACING.fullmatch(prop):
            for m in PX.finditer(value):
                px = float(m.group(1))
                # A hairline, 2px or less, is a line's own width, never a space.
                if px % mine["space"] and abs(px) > 2:
                    yield m.group(0), spaced(px, mine["space"])


def look(subject: str, g: int) -> list:
    """Every line outside my look in one generation's variations' own styles, or the verdict line when none."""
    mine = my_look()
    folder = os.path.join(ROUTES, subject, f"g{g}")
    files = sorted(glob.glob(os.path.join(folder, "v[0-9]*.tsx")),
                   key=lambda p: int(re.search(r"v(\d+)\.tsx$", p).group(1)))
    if not files:
        sys.exit(f"{subject} g{g} holds no variation.")
    out = []
    for path in files:
        with open(path) as f:
            text = f.read()
        # A page 1100 draws wears the page rules, never my look: it is not checked.
        if ".claude/pages/styles/" in text:
            out.append(f"Not checked: {os.path.basename(path)} draws a page 1100 draws.")
            continue
        lines = uncommented(text)
        seen = set()
        for n, line in enumerate(lines, 1):
            for value, nearest in checked(line, mine):
                if (n, value) not in seen:
                    seen.add((n, value))
                    out.append(f"Outside my look: {os.path.basename(path)}:{n} {value} — {nearest}")
    return out or [f"Inside my look: g{g}."]


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Every prototype lives in code/prototypes/, one Vite app band 00 serves on 1400 for every "
                    "session: the prototype page at /, for the subject and session its query names, and every "
                    "variation at its route. A subject is two folders: code/prototypes/<subject>/ holds g<N>.json "
                    "per generation, code/prototypes/src/routes/<subject>/ holds g<N>/v<M>.tsx per variation. "
                    "Checking a round holds its subject too. The subject held "
                    "sits in the session's own folder, so its stop deletes it with the rest.")
    sub = ap.add_subparsers(dest="verb", required=True)
    a = sub.add_parser("ask", help="opens one drawing session on my newest message to NN, word for word: names its subject, "
                                   "claims g1, keeps today's real page, and leaves nobody behind it. Codex draws, unless my "
                                   "words say with Gemini or with Claude; two named, two sessions")
    a.add_argument("nn")
    a.add_argument("--mine", default="", help="the part of a message of mine that asks, quoted, when it holds more")
    a.add_argument("--page", default="", help="the page to keep when my words name none or several: "
                                              "customer:/settings/themes, operator:/members, 1100:/agenda, or none")
    a.add_argument("--ai", default="", help="an account my words name, as gemini-1")
    a.add_argument("--model", default="", help="a model my words name")
    a.add_argument("--effort", default="", help="an effort my words name")
    w = sub.add_parser("builder", help="starts the one fresh Claude session that builds the look I locked, on a subject "
                                       "`ask` started")
    w.add_argument("subject")
    w.add_argument("pick", help='my pick, as my page types it: "g1/v1 · A: look 2"')
    s = sub.add_parser("hold", help="seat NN holds SUBJECT, and no other session does")
    s.add_argument("nn")
    s.add_argument("subject")
    sub.add_parser("status", help="whether 1400 is up, NN's subject, and its winner while locked; bare, each prototype I can "
                                  "look at, and the one session showing it").add_argument("nn", nargs="?")
    k = sub.add_parser("lock-in", help="keeps PICK, as g2/v3, and deletes every other variation")
    k.add_argument("subject")
    k.add_argument("pick")
    k.add_argument("--looks", default="", help="a variation with groups keeps one look in each: 1,4")
    b = sub.add_parser("build", help="NN becomes SUBJECT's winner's builder, in the place of any other; before my lock-in "
                                       "too, on a subject `ask` started")
    b.add_argument("nn")
    b.add_argument("subject")
    r = sub.add_parser("remove", help="deletes SUBJECT whole, and every session's hold on it")
    r.add_argument("subject")
    r.add_argument("--winner", action="store_true", help="the same for a locked winner; without it, refused")
    sub.add_parser("claim", help="takes the next generation's number for this writer alone, and prints it") \
        .add_argument("subject")
    sub.add_parser("save", help="NN lets go of its subject, kept whole for later").add_argument("nn")
    e = sub.add_parser("check", help="measures each variation of ROUND where its record says it changed, Mac and phone, presses "
                                     "each button there once, says what is wrong, and leaves NN's Screenshots tab four pictures "
                                     "of each at most, and one a different fault; twice at most. A locked round is checked whole, "
                                     "once, its faults alone pictured. g2/v1 checks one")
    e.add_argument("nn")
    e.add_argument("subject")
    e.add_argument("round", type=lambda p: m.groups(default="") if (m := re.fullmatch(r"g(\d+)(?:/(v\d+))?", p))
                   else ap.error(f"{p!r} names no round. Write it as g2, or g2/v1."))
    e.add_argument("--do", action="append", default=[],
                   help='done first, in order: "click text=Held 2", "type textarea=Some words", '
                        '"drag .grip 0,120" or "read .why"')
    e.add_argument("--data", default="", help='what fills it as it opens, an end\'s own name: "Held once"')
    e.add_argument("--step", default="", help='the screen it opens on: "The link"')
    e.add_argument("--who", default="", help='who walks: "Company"')
    st = sub.add_parser("site", help="keeps Today for a round of a built screen: my local site, built whole, its answers "
                                     "recorded; refused when it differs from the site at any size")
    st.add_argument("subject")
    st.add_argument("which", help="customer or operator: the console the screen sits in")
    st.add_argument("pages", nargs="+", help='each step and its address: "Support=/help"')
    st.add_argument("--login", default="", help="the made-up login it opens with, when its data matters")
    kp = sub.add_parser("keep", help="keeps Proposed, from the change NN made in its own copy of my code, beside that Today; "
                                     "refused when a page fails to draw, or Today is not the site, or nothing changed")
    kp.add_argument("nn")
    kp.add_argument("subject")
    kp.add_argument("pick", type=lambda p: PICK.fullmatch(p).groups() if PICK.fullmatch(p)
                    else ap.error(f"{p!r} names no variation. Write it as g2/v1."))
    # Two old words, for a session that read them: they go once none of them runs.
    e.add_argument("--path", dest="who", default="", help="--who's old word")
    old = sub.add_parser("see", help="check's old word")
    old.add_argument("nn")
    old.add_argument("subject")
    old.add_argument("round", type=lambda p: PICK.fullmatch(p).groups() if PICK.fullmatch(p)
                     else ap.error(f"{p!r} names no variation. Write it as g2/v1."))
    old.add_argument("--look", default="")
    old.add_argument("--size", default="")
    old.set_defaults(do=[], data="", step="", who="")
    sub.add_parser("happens", help="what can happen in each flow, as its almanac chart draws it, cited as a "
                                   "generation cites it").add_argument("flows", nargs="+")
    c = sub.add_parser("copy", help="NEW starts from OLD's locked winner whole, as its g1/v1; NN holds it")
    c.add_argument("nn")
    c.add_argument("old")
    c.add_argument("new")
    c.add_argument("--from", dest="source", default="",
                   help="g5/v1 starts from that generation instead, locked or not, once its steps are settled")
    sub.add_parser("size", help="each person's walk in SUBJECT's newest record: steps, ways, outcomes drawn and "
                                "not").add_argument("subject")
    new = sub.add_parser("start", help="a small piece's generation 1, ready to draw from its real PART, or a new page's, in its "
                                       "console's frame: its file and record written, held by NN; prints the part or the "
                                       "frame, its look and its rules")
    new.add_argument("nn")
    new.add_argument("subject")
    new.add_argument("part", help="code/web-console/frontend/src/parts/button.tsx, or customer or operator for a new page")
    new.add_argument("--who", required=True, help='who looks at it: "Team member"')
    new.add_argument("--looks", action="append", default=[], help='the looks to draw, I pick one: "Outline, Solid, Quiet"')
    lk = sub.add_parser("look", help="one line per value in GENERATION's variations outside tokens.css, with its "
                                     "nearest stored value; never blocks")
    lk.add_argument("subject")
    lk.add_argument("generation", type=lambda g: int(g[1:]) if re.fullmatch(r"g\d+", g)
                    else ap.error(f"{g!r} names no generation. Write it as g2."))
    args = ap.parse_args()

    if not os.path.isdir(APP):
        sys.exit(NO_APP)
    # A lock-in's whole check opens every screen, size and language, and no round waits on it: it alone takes its turn.
    if args.verb in ("ask", "site", "keep") or args.verb in ("check", "see") and not winner(named(args.subject)):
        heavy.unlined()
    if args.verb == "look":
        print("\n".join(look(named(args.subject), args.generation)))
    elif args.verb == "claim":
        print(claim(named(args.subject)))
    elif args.verb == "ask":
        import prototype_ask  # it opens panes: no other verb pays for it
        print("\n".join(line for *_, line in prototype_ask.opened(
            prototype_ask.my_words(args.nn, args.mine), args.page, args.ai, args.model, args.effort, args.nn or "")))
    elif args.verb == "builder":
        import prototype_ask
        subject = named(args.subject)
        if not prototype_asked.asked(subject):
            sys.exit(f"{subject} was not started from my own words: the session holding it builds it.")
        row, why = prototype_ask.builder(subject, args.pick, prototype_ask.panes.me() if os.environ.get("CLAUDE_CODE_SESSION_ID") else "")
        if why := why or prototype_ask.built(subject, row):
            sys.exit(why)
        print(f"Session {row['n']}, a fresh Claude, builds {subject} {args.pick}.")
    elif args.verb in ("check", "see"):
        import prototype_check  # its browser brings much along: no other verb pays for it
        said, well = prototype_check.check(args.nn, named(args.subject), int(args.round[0]), args.round[1],
                                           [prototype_check.acted(a) for a in args.do], args.data, args.step, args.who)
        print(said)
        sys.exit(0 if well else 1)
    elif args.verb in ("site", "keep"):
        import prototype_site  # its browser brings much along too
        subject = named(args.subject)
        print(prototype_site.site(subject, args.which, args.pages, args.login) if args.verb == "site"
              else prototype_site.keep(args.nn, subject, int(args.pick[0]), args.pick[1]))
    elif args.verb == "start":
        print(prototype_start.start(named(args.subject), args.part, args.who,
                                    [t.strip() for t in ",".join(args.looks).split(",") if t.strip()]))
        hold(args.nn, args.subject)
    elif args.verb == "happens":
        for flow in args.flows:
            found = happens(flow)
            print("\n".join(f"{h['chart']}{f' — {h["name"]}' if h['edge'] else ''}" for h in found)
                  or f"The almanac draws no flow {flow}.")
    elif args.verb == "copy":
        print(copy(named(args.old), named(args.new), args.source))
        hold(args.nn, args.new)
    elif args.verb == "size":
        print(size(named(args.subject)))
    elif args.verb == "hold":
        hold(args.nn, named(args.subject))
        print(f"{PORT} · {args.subject} · " + ("up" if ports.answering(PORT) else "down"))
    elif args.verb == "save":
        # What /prototype-save does, for an AI its hook never reaches.
        subject = subject_of(args.nn)
        if not subject or winner(subject):
            sys.exit(f"{subject} is locked in already." if subject else f"Session {args.nn} holds no prototype.")
        if why := before_shown(args.nn, subject):
            sys.exit(f"Not saved yet. {why}, then save it again.")
        stamp(args.nn, subject)
        release(args.nn)
        print(f"{subject} saved, as session {args.nn}'s.")
    elif args.verb == "status" and not args.nn:
        print("\n".join(f"{subject} · session {nn}" for nn in sorted(registry.entries()) if (subject := on_hub(nn)))
              or "No session shows a prototype.")
    elif args.verb == "status":
        # A locked subject says so, and what follows: 1100 frames no tab for it.
        subject = subject_of(args.nn)
        pick = winner(subject) if subject else ""
        print(f"{PORT} · {subject or 'no subject'} · "
              + (f"locked in {pick}, so 1100 shows no Prototype tab · " if pick else "")
              + ("up" if ports.answering(PORT) else "down"))
    elif args.verb == "lock-in":
        print(lock_in(named(args.subject), args.pick, args.looks))
    elif args.verb == "build":
        # Only a winner has a builder: one session, which this moves. One asked for in my own words may be given its
        # builder before I lock it.
        subject = named(args.subject)
        if (ask := prototype_asked.asked(subject)) and not winner(subject):
            registry.write_whole(os.path.join(APP, subject, prototype_asked.ASK),
                                 json.dumps({**ask, "builds": args.nn}, indent=2, ensure_ascii=False) + "\n")
            return print(f"Session {args.nn} builds {subject} once I lock a look.")
        if not mark(subject, args.nn):
            sys.exit(f"{subject} holds no winner, so nothing is built. Nothing was marked.")
        print(f"Session {builder(subject)[0]} builds {subject}. Once all of it is live, it runs /prototype-remove {subject}.")
    else:
        subject = named(args.subject)
        pick = winner(subject)
        if pick and not args.winner:
            sys.exit(f"{subject} keeps its winner, {pick}, until its real version is built. "
                     "Add --winner to remove it anyway. Nothing was removed.")
        print(remove(subject))


if __name__ == "__main__":
    main()
