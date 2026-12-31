"""prototypes.py — the prototypes app's subjects: who holds one, where it shows, how it ends."""

import glob
import json
import os
import re
import shutil

import plans
import project
import registry

APP = os.path.join(registry.ROOT, "code", "prototypes")
ROUTES = os.path.join(APP, "src", "routes")
# What the family says, in one line, in a project without the app.
NO_APP = "This project has no prototypes app in code/prototypes/. Its first prototype mission builds one."
SUBJECT = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# Send's words after a whole pick with no note: g1/v1 — I lock it in; this
# is my lock-in. tools/objectives.py marks a mission's wait on it by them.
LOCK_IN = "I lock it in; this is my lock-in"

# The one app, band 00's, with the shift in force: 21400 while it holds.
PORT = 1400 + project.SHIFT
# Where the app sits, on 1400 and on 1100 alike: vite.config.ts's base.
# 1100 frames it from its own origin: the Claude app's browser panel refuses any other local port.
BASE = "/proto/"

# The sizes a frame copies, the default first, for the Size menu and for the check of a round kept whole. Our
# screens change layout at 768 and 1024 wide, and stop growing past 1440: each size proves one layout or one
# edge. A phone's frame hides its scroll bar.
SIZES = [
    {"key": "wide", "name": "Widescreen", "w": 1920, "h": 1080},
    {"key": "laptop", "name": "Laptop", "w": 1366, "h": 768},
    {"key": "tablet-land", "name": "Tablet landscape", "w": 1024, "h": 768},
    {"key": "tablet", "name": "Tablet portrait", "w": 768, "h": 1024},
    {"key": "phone-land", "name": "Phone landscape", "w": 844, "h": 390, "phone": True},
    {"key": "phone", "name": "Phone portrait", "w": 390, "h": 844, "phone": True},
    {"key": "phone-small", "name": "Small phone", "w": 360, "h": 800, "phone": True},
]

# Folders of the app itself, which a subject's name can never take, and
# my-look, the route showing each console's look, walks, my Walks page, and walks-hunt, its copy.
TAKEN = {"src", "node_modules", "public", "my-look", "walks", "walks-hunt", "walks-mine"}
# Where My look shows each console's look, and our public page's, under BASE.
MY_LOOK = ("web-console", "admin-console", "public-page")

# The key a lock-in writes into the one generation it keeps.
LOCKED = "locked"

# The session that last held a subject, beside its generations.
STAMP = "session.json"
# The session building a winner, beside its generations: its number and session id, and its plan's lead.
BUILDER = "builder.json"
# How often each variation was checked, beside its generations: prototype_check.py counts it.
CHECKS = "checks.json"
# My words, "sent" on each round, {"on": its generation, "words"}, beside them: the next round answers each.
NOTES = "notes.json"
# What a winner's file looks like inside a mission, or my words: its subject.
WINNER_FILE = re.compile(r"code/prototypes/src/routes/([a-z0-9]+(?:-[a-z0-9]+)*)/")
# What a winner's builder may save without landing it: the prototypes app itself.
NOT_THE_BUILD = "code/prototypes/"

GEN = re.compile(r"g(\d+)\.json")


def generations(folder: str) -> list:
    """Every generation in a folder, as (number, path), oldest first."""
    found = []
    for path in glob.glob(os.path.join(folder, "g*.json")):
        if m := GEN.fullmatch(os.path.basename(path)):
            found.append((int(m.group(1)), path))
    return sorted(found)


def subject_file(nn: str) -> str:
    return os.path.join(registry.folder(nn), registry.PROTOTYPE)


def taken(nn: str) -> str:
    """The subject session NN's own file names, held by it alone or not, or nothing."""
    try:
        return (registry.kept(subject_file(nn), registry.words) or "").strip()
    except OSError:
        return ""


def subject_of(nn: str) -> str:
    """The subject session NN holds, no other session holding it, or nothing."""
    subject = taken(nn)
    return subject if subject and holder(subject) == nn else ""


def holders(subject: str) -> list:
    """Every session whose file names this subject, lowest number first."""
    return [nn for nn in sorted(registry.listing(registry.WORK))
            if re.fullmatch(r"\d{2}", nn) and taken(nn) == subject]


def holder(subject: str) -> str:
    """The one session showing this subject: the one that asked for its drawing, else the last to take it, or nothing."""
    # Another company's AI may not remove another session's file, so two can name one subject: hold().
    found, held = holders(subject), registry.entries()
    # A folder left behind by a session that ended shows nothing.
    found = [nn for nn in found if nn in held] or found
    if len(found) < 2:
        return "".join(found)
    import ties  # ties' own imports reach far: named only once two sessions meet
    asked = {ties.launcher(nn, held) for nn in found}
    return next((nn for nn in found if nn in asked), None) or next((nn for nn in found if nn == stamped(subject)[0]), found[0])


def stamped(subject: str) -> tuple:
    """The session that last held this subject, as (number, title), or two blanks."""
    try:
        with open(os.path.join(APP, subject, STAMP)) as f:
            d = json.load(f)
        return d.get("number", ""), d.get("title", "")
    except (OSError, ValueError, AttributeError):
        return "", ""


def stamp(nn: str, subject: str) -> None:
    """Stamp session NN's number and title on this subject, when it changes."""
    title = (registry.entries().get(nn) or {}).get("title", nn)
    if stamped(subject) == (nn, title) or not os.path.isdir(os.path.join(APP, subject)):
        return
    with open(os.path.join(APP, subject, STAMP), "w") as f:
        json.dump({"number": nn, "title": title}, f, indent=2, ensure_ascii=False)
        f.write("\n")


def hold(nn: str, subject: str) -> None:
    """Session NN now holds this subject, and no other session does."""
    # Written only when it changes, so 1100 hears a new subject, never a rewrite.
    if not os.path.isdir(registry.folder(nn)):
        return
    for other in holders(subject):
        if other != nn:
            try:
                os.remove(subject_file(other))
            except OSError:
                pass  # its lock refuses an outside AI: holder() then says which of the two shows it
    stamp(nn, subject)
    if taken(nn) != subject:
        with open(subject_file(nn), "w") as f:
            f.write(subject + "\n")


def release(nn: str) -> str:
    """Session NN lets go of its subject, which stays whole; returns it, or nothing."""
    subject = subject_of(nn)
    if taken(nn):
        try:
            os.remove(subject_file(nn))
        except OSError:
            pass
    return subject


def on_hub(nn: str) -> str:
    """The subject session NN's hub frames: one it holds, not locked in; else nothing."""
    subject = subject_of(nn)
    if not subject or not os.path.isdir(os.path.join(APP, subject)) or winner(subject):
        return ""
    return subject


def rounds(subject: str) -> dict:
    """How many generations and variations a subject holds, and when its newest was written, or first claimed."""
    home = os.path.join(APP, subject)
    gens, drawn = generations(home), 0
    for _, path in gens:
        found = (registry.loaded(path) or {}).get("variations")
        drawn += len(found) if isinstance(found, list) else 0
    dated = [gens[-1][1]] if gens else glob.glob(os.path.join(home, "g*.claim"))
    return {"generations": len(gens), "variations": drawn, "at": min(map(os.path.getmtime, dated), default=0)}


def shelf() -> tuple:
    """1400's library, as (locked, saved), each newest first."""
    # Locked holds every winner; saved holds every other subject no hub frames.
    # A subject carrying a builder is never under saved.
    held, live = registry.entries(), registry.claude_records()
    holding, framed = {}, set()
    for nn in held:
        if subject := subject_of(nn):
            holding.setdefault(subject, nn)
            if on_hub(nn):
                framed.add(subject)
    locked, saved = [], []
    for home in glob.glob(os.path.join(APP, "*", "")):
        subject = os.path.basename(os.path.dirname(home))
        gens = generations(home)
        if subject in TAKEN or not gens or subject in framed:
            continue
        try:
            with open(gens[-1][1]) as f:
                newest = json.load(f)
        except (OSError, ValueError):
            continue
        number, title = stamped(subject)
        if not number and subject in holding:
            number = holding[subject]
            title = held[number].get("title", number)
        pick = winner(subject)
        first = (newest.get("variations") or [{}])[0]
        g = newest.get("generation", gens[-1][0])
        maker = builder(subject, held, live)[0]
        entry = {"subject": subject, "number": number, "title": title, **rounds(subject), "pick": pick,
                 "shown": f"g{g}/{first.get('id', '')}",
                 "route": first.get("route", "") if first.get("real", True) else "",
                 "builder": maker}
        (locked if pick or maker else saved).append(entry)
    newest_first = lambda xs: sorted(xs, key=lambda e: -e["at"])
    return newest_first(locked), newest_first(saved)


def winners() -> list:
    """Every subject holding a winner."""
    return sorted(s for home in glob.glob(os.path.join(APP, "*", ""))
                  if (s := os.path.basename(os.path.dirname(home))) not in TAKEN and winner(s))


def builder(subject: str, held: dict = None, live: dict = None) -> tuple:
    """A winner's builder, as (number, title, whether its process runs), or three blanks."""
    # Its session id finds its number today, a claim or renumber since included.
    try:
        with open(os.path.join(APP, subject, BUILDER)) as f:
            d = json.load(f)
    except (OSError, ValueError):
        return "", "", False
    if not isinstance(d, dict):
        return "", "", False
    held = registry.entries() if held is None else held
    live = registry.claude_records() if live is None else live
    sid = d.get("session_id") or ""
    nn = (registry.number_of(sid, held) if sid else None) or d.get("number") or ""
    mine = held.get(nn) or {}
    ours = bool(mine) and (not sid or mine.get("session_id") == sid)
    runs = ours and bool(registry.pid_of(mine, live))
    return nn, mine.get("title", "") if ours else "", runs


def mark(subject: str, nn: str = "", session_id: str = "") -> bool:
    """This winner's builder is now session NN, or the session with this id; whether a winner was there."""
    if not winner(subject) or not (nn or session_id):
        return False
    if nn and not session_id:
        session_id = (registry.entries().get(nn) or {}).get("session_id") or ""
    if session_id and not nn:
        nn = registry.number_of(session_id) or ""
    path = os.path.join(APP, subject, BUILDER)
    lead = plans.team(nn)
    new = {"number": nn, "session_id": session_id, **({"plan": lead} if lead else {})}
    try:
        with open(path) as f:
            if json.load(f) == new:
                return True
    except (OSError, ValueError):
        pass
    with open(path, "w") as f:
        json.dump(new, f, indent=2)
        f.write("\n")
    return True


def shared(subject: str) -> str:
    """The lead of the plan whose missions all build this winner, or ""."""
    try:
        with open(os.path.join(APP, subject, BUILDER)) as f:
            d = json.load(f)
    except (OSError, ValueError):
        return ""
    if not isinstance(d, dict):
        return ""
    nn, title, _ = builder(subject)
    lead = d.get("plan") or (plans.team(nn) if title else "")
    return lead if lead and plans.plan(lead).get("stages") else ""


def keeper(subject: str, row: str, team: str = "") -> str:
    """The session keeping this winner from session ROW, of lead TEAM's plan when it has one, or ""."""
    # One plan's lead, writer and missions share a look; once its builder stops, the plan still holds it.
    lead, (nn, _, runs) = shared(subject), builder(subject)
    if lead and lead == team:
        return ""
    if runs and nn != row:
        return nn
    seat = registry.entries().get(lead) or {}
    return lead if lead and lead != row and registry.pid_of(seat, registry.claude_records()) \
        and plans.unfinished(lead) else ""


def builds(nn: str, subject: str) -> bool:
    """Whether session NN is this winner's builder."""
    return bool(nn) and builder(subject)[0] == nn


# My words naming a session as a winner's builder: "session NN builds <subject>".
BUILDS = re.compile(r"\bsession\s+(\d{2})\b[^.!?\n]*?\bbuil(?:d|ds|t|ding)\b", re.I)


def told(prompt: str, session_id: str) -> list:
    """Move each builder a prompt of mine names, as (subject, number)."""
    # A mission file the prompt names, holding a winner's file, makes this session its builder.
    found = winners()
    if not found:
        return []
    moved = []
    for sentence in re.split(r"(?<=[.!?])\s+|\n", prompt):
        m = BUILDS.search(sentence)
        if not m or len(set(re.findall(r"\bsession\s+(\d{2})\b", sentence, re.I))) != 1:
            continue
        for subject in found:
            if re.search(rf"(?<![\w-]){re.escape(subject)}(?![\w-])", sentence) and mark(subject, m.group(1)):
                moved.append((subject, m.group(1)))
    me = registry.number_of(session_id) or ""
    for subject in sorted(missioned(prompt) & set(found)):
        nn, _, runs = builder(subject)
        if (not runs or nn == me) and not keeper(subject, me, plans.team(me)) and mark(subject, session_id=session_id):
            moved.append((subject, builder(subject)[0]))
    return moved


def missioned(text: str) -> set:
    """Each subject whose winner's file a mission file TEXT names holds."""
    out = set()
    for path in re.findall(r"\.claude/state/sessions/\d{2}/missions/[^\s`,'\"]+?\.md", text):
        try:
            with open(os.path.join(registry.ROOT, path)) as f:
                out |= set(WINNER_FILE.findall(f.read()))
        except OSError:
            continue
    return out


def held(message: str, row: str = "", team: str = "") -> list:
    """Each winner a launch's message names while a session but ROW, or a plan but lead TEAM's, builds it."""
    named = missioned(message) | set(WINNER_FILE.findall(message))
    return [(subject, nn) for subject in sorted(named & set(winners())) if (nn := keeper(subject, row, team))]


def held_refusal(subject: str, nn: str, row: str) -> str:
    """Why a launch naming a winner session NN builds is refused, with my way through."""
    return (f"its mission names {subject}'s winner, and session {nn} builds it while it runs. "
            f"Only my words move it: \"Session {row} builds {subject}.\"")


def ends(subject: str, nn: str) -> bool:
    """Whether seat NN, as held today, builds this winner, and no other mission of its plan still does."""
    # A number is handed out again: a fresh session on a gone builder's number would delete its look.
    if not nn or builder(subject)[0] != nn:
        return False
    with open(os.path.join(APP, subject, BUILDER)) as f:
        sid = json.load(f).get("session_id") or ""
    if sid != (registry.entries().get(nn) or {}).get("session_id"):
        import transcripts  # transcripts imports handover, which every prompt would pay for
        if not any(os.path.basename(p) == f"{sid}.jsonl" for p in transcripts.copied_from(nn)):
            return False
    lead = shared(subject)
    return not lead or not plans.unfinished(lead, {nn})


def landed(numbers: set, paths: list) -> list:
    """Delete each winner a plan shares, once its last mission saves its code; returns the subjects."""
    # A lone builder saves part by part, so no save says its look is whole: it removes the look itself, by ends().
    if not any(p.startswith("code/") and not p.startswith(NOT_THE_BUILD) for p in paths):
        return []
    teams = {plans.team(nn) for nn in numbers}
    gone = [s for s in winners() if (lead := shared(s)) and lead in teams and not plans.unfinished(lead, numbers)]
    for subject in gone:
        remove(subject)
    return gone


def winner(subject: str) -> str:
    """The variation a lock-in kept, as g2/v3, or nothing."""
    # Only the newest generation decides: one built on a winner, to rework it, reopens it until a lock-in again.
    gens = generations(os.path.join(APP, subject))
    if not gens:
        return ""
    path = gens[-1][1]
    try:
        with open(path) as f:
            gen = json.load(f)
    except (OSError, ValueError):
        return ""
    if gen.get(LOCKED) and gen.get("variations"):
        return f"{os.path.basename(path)[:-5]}/{gen['variations'][0]['id']}"
    return ""


def looks(variation: dict) -> tuple:
    """A variation's looks, as (groups, shown): looks in one group compete, one with no group is only shown."""
    groups, shown = {}, []
    for look in variation.get("looks") or []:
        if not isinstance(look, dict) or look.get("n") in (None, ""):
            continue
        if look.get("group"):
            groups.setdefault(str(look["group"]), []).append(look)
        else:
            shown.append(look)
    return groups, shown


def remove(subject: str) -> str:
    """Delete one subject whole, with its builder, its routes and every session's hold on it."""
    gone = [d for d in (os.path.join(APP, subject), os.path.join(ROUTES, subject))
            if os.path.isdir(d)]
    for d in gone:
        shutil.rmtree(d)
    for nn in registry.listing(registry.WORK):
        if re.fullmatch(r"\d{2}", nn) and taken(nn) == subject:
            try:
                os.remove(subject_file(nn))
            except OSError:
                pass
    return f"{subject} removed." if gone else f"{subject} holds nothing."
