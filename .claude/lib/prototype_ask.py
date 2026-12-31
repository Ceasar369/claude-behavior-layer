"""prototype_ask.py — a prototype started from my own words: one drawing session opened on them, and one fresh builder once I lock a look."""
# No Claude session writes a brief or waits. tools/prototype.py's `ask` opens a drawer, its `builder` a builder, and
# tools/prototype-page.py's Send does both. A subject started so keeps my words in prototype_asked.ASK: any other still
# answers to the session holding it, as before.

import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

import ais
import iterm
import launch
import page
import panes
import prototype_asked
import prototypes
import registry
import transcripts

# Who may draw, by my words "with Gemini". Codex, unsaid.
DRAWERS = ("codex", "gemini", "claude")
NAMED = re.compile(rf"\bwith\s+((?:{'|'.join(DRAWERS)})(?:(?:\s*,\s*|\s+and\s+|\s*,\s*and\s+)(?:{'|'.join(DRAWERS)}))*)\b", re.I)
# System's chart sets each one's model and effort, by these works.
DRAWS, CLAUDE_WORK = launch.DRAWING
# 1100's own pages, as I name them.
RAIL = {name: f"/{name}" for name in ("system", "files", "skills", "library", "agenda", "groups")} | {
    "prototypes": prototypes.BASE}
# Several sessions save my sites' code at once: a page they moved while it was kept is kept again, so often at most.
TRIES = 3
PLACE = re.compile(r"(customer|operator|1100):(/\S*)")
# Words that name no subject.
SMALL = {"a", "an", "the", "my", "our", "this", "that", "for", "of", "in", "on", "to", "and", "with", "me", "please", "how", "new",
         "would", "could", "should", "look", "looks", "page", "screen", "tab", "prototype", "i", "it", "its", "want", "see", "is", *DRAWERS}


class Several(SystemExit):
    """My words name several pages: what a session types next, and, by named(), what my page asks me."""

    def __init__(self, found: list):
        self.found = found
        super().__init__("My words name more than one page. Run this again with one:\n"
                         + "\n".join(f"  --page {site}:{at}" for _, site, at in found))

    def named(self) -> str:
        return " or ".join(f"{site} {name}" for name, site, _ in self.found)


def my_words(nn: str, quote: str = "") -> str:
    """My message asking session NN for a prototype, word for word: its newest, or the part QUOTE holds."""
    if quote:
        if not page.tool("launch").said_mine(nn, quote):
            sys.exit("No message of mine to this session holds those words. Quote them whole, or leave --mine out: my newest "
                     "message is taken as it stands.")
        return quote.strip()
    path = (registry.entries().get(nn) or {}).get("transcript", "")
    said = transcripts.newest_mine(path) if os.path.isfile(path) else ""
    said = re.sub(r"^/4-prototype\b\s*", "", said).strip()
    if not said:
        sys.exit(f"Session {nn} holds no message of mine asking for a prototype.")
    return said


def drawers(words: str) -> list:
    """Each company my words name to draw, or Codex."""
    found = NAMED.search(words)
    return list(dict.fromkeys(re.findall("|".join(DRAWERS), found.group(1).lower()))) if found else ["codex"]


def places() -> list:
    """Each page of mine the script can keep, as (its name in words, its site, its address)."""
    import prototype_site
    out = []
    for site, (front, *_) in prototype_site.SITES.items():
        top = os.path.join(registry.ROOT, front, "src", "routes")
        for path in glob.glob(os.path.join(top, "**", "*.tsx"), recursive=True):
            parts = os.path.relpath(path, top).removesuffix(".tsx").split(os.sep)
            # A "-" file is a part, a "$" one opens on one project's id: --page names that address.
            if any(p.startswith(("-", "__")) or "$" in p for p in parts) or ".test" in path:
                continue
            at = [p.rstrip("_") for p in parts if not p.startswith("_") and p != "index"]
            if at:
                out.append((at[-1].replace("-", " "), site, "/" + "/".join(at)))
    return sorted({*out, *((name, "1100", at) for name, at in RAIL.items())})


def place(words: str, named: str = "") -> tuple:
    """The page my WORDS name, as (its name, its site, its address), or three blanks for one never built."""
    if named == "none":
        return "", "", ""
    if named:
        if not (m := PLACE.fullmatch(named)):
            sys.exit(f"{named!r} names no page. Write it as customer:/settings/themes, operator:/members, 1100:/agenda, or none.")
        last = m.group(2).split("?")[0].rstrip("/").split("/")[-1]
        return last.replace("-", " ") or "home", m.group(1), m.group(2)
    said = " ".join(words.lower().split())
    # My docs, emails and public page keep their own ways: the recipe names each.
    if re.search(r"\b(?:docs?|documentation|e-?mails?|hosted)\b", said):
        return "", "", ""
    found = [p for p in places() if re.search(rf"\b{re.escape(p[0])} (?:page|screen|tab)\b", said)]
    for site in ("customer", "operator", "1100"):
        if re.search(rf"\b{site}\b", said) and any(p[1] == site for p in found):
            found = [p for p in found if p[1] == site]
    if len(found) > 1:
        raise Several(found)
    return found[0] if found else ("", "", "")


def subject_for(name: str, words: str) -> str:
    """A new subject's name, its folder taken: the page's, else the first three words that say what it is."""
    said = re.split(r"[.!?\n]", re.sub(r"^.*?\bprototype\b", "", words, count=1, flags=re.I | re.S) or words)[0]
    plain = [w for w in re.findall(r"[a-z0-9]+", (name or said).lower()) if name or w not in SMALL]
    stem, n = "-".join(plain[:3]) or "idea", 1
    while True:
        subject = stem if n == 1 else f"{stem}-{n}"
        n += 1
        if subject in prototypes.TAKEN or os.path.exists(os.path.join(prototypes.ROUTES, subject)):
            continue
        try:
            os.makedirs(os.path.join(prototypes.APP, subject))
            return subject
        except FileExistsError:
            continue


def today(subject: str, name: str, site: str, at: str) -> str:
    """Keep the real page for a drawer that cannot log in; what it is told of it. Exits with why when it cannot."""
    if not site:
        return ("No page of my consoles or of 1100 was matched, so none is kept. My docs, an email or my public page: "
                "the recipe's step 2 says how you show today's. Something never built has no Today.")
    if site == "1100":
        r = subprocess.run([sys.executable, os.path.join(registry.ROOT, ".claude", "tools", "prototype-freeze.py"),
                            "page", subject, at], capture_output=True, text=True)
        if r.returncode:
            sys.exit((r.stderr or r.stdout).strip()[-600:])
        return f"Today is kept: 1100's {at}, frozen whole in {r.stdout.strip()}."
    import prototype_site  # its browser brings much along
    for left in range(TRIES - 1, -1, -1):
        try:
            return f"{prototype_site.site(subject, site, [f'{name.capitalize()}={at}'])} It is the {site} console's {at}."
        except SystemExit as why:
            if not left or not str(why).endswith(prototype_site.AGAIN):
                raise


def boots(row: dict, by: str = "") -> str:
    """Open ROW's pane and hand it its message, tied to session BY when one asked: why it did not start, or ""."""
    try:
        why = " ".join(launch.problems([row]))
        pane = "" if why else launch.place(row, {}, {})
        if pane:
            launch.start(row, pane)
            if launch.arrive(row, pane, by):
                return ""
            why = row["why"]
    except Exception as e:
        why = f"{type(e).__name__}: {e}."
    registry.release(row["n"])
    return why or iterm.unopened()


def seat(subject: str, by: str = "") -> dict:
    """A launch row, its number held, below BY, a session's number or a pane, or in a tab of its own on my press; {} when none is free."""
    n = next((c for c in launch.free(draws=True) if registry.reserve(c)), "")
    if n and by:
        return {"n": n, "name": subject, "at": {"anchor": f"p:{panes.anchor(by)}", "side": "down"}}
    windows = iterm.tree() if n else []
    return {"n": n, "name": subject, "tab": "N1", "win": f"L:{windows[0]['window']}" if windows else "N1"} if n else {}


def row_for(subject: str, ai: str, model: str = "", effort: str = "", by: str = "") -> dict:
    """The launch row of a drawer: its company's account, model and effort by System's chart, unless my words named them."""
    row = seat(subject, by)
    if not row:
        return {}
    company = ai.split("-")[0]
    if company == "claude":
        row.update(work=CLAUDE_WORK, model=model, effort=effort, account=ai.partition("-")[2])
        launch.take_row(row)
    elif ai == ais.WORK[DRAWS]["ai"].split("-")[0] and not model and not effort:
        row.update({k: ais.WORK[DRAWS][k] for k in ("ai", "model", "effort")})
    else:
        row.update(ai=ai, model=model, effort=effort)
    return row


def message(subject: str, words: str, kept: str) -> str:
    return (f"You draw my prototype {subject}, alone, from my own words. They are: \"{words}\" This message is your brief, and no "
            f"session stands behind you. Read {prototype_asked.RECIPE}, whole, then the page you change, and nothing else "
            f"unless your check fails on it. Follow it: it stands in for any other file a document tells you to read. g1 is "
            f"claimed for you: claim nothing. {kept} Done when: g1 shows on my Prototypes page, its check read clean, and "
            "your turn shows it to me · 2 minutes.")


def keep(subject: str, ask: dict) -> None:
    registry.write_whole(os.path.join(prototypes.APP, subject, prototype_asked.ASK),
                         json.dumps(ask, indent=2, ensure_ascii=False) + "\n")


def opened(words: str, named: str = "", ai: str = "", model: str = "", effort: str = "", by: str = "") -> list:
    """One drawing session a company named, each on its own subject: (subject, number, line) each. Exits when one cannot start."""
    name, site, at = place(words, named)
    said = []
    for company in [ai] if ai else drawers(words):
        began = time.time()
        subject = subject_for(name, words)
        row = {}

        def undo(why: str) -> None:
            shutil.rmtree(os.path.join(prototypes.APP, subject), ignore_errors=True)
            if row:
                registry.release(row["n"])
            sys.exit("\n".join([*(line for *_, line in said), f"{subject} did not start, and nothing of it is left: {why}"]))
        try:
            kept = today(subject, name, site, at)
        except SystemExit as why:
            undo(str(why))
        row = row_for(subject, company, model, effort, by)
        if not row:
            undo("No number is free.")
        n = row["n"]
        page.tool("prototype").claim(subject, n)
        row["message"] = message(subject, words, kept)
        # Before its pane opens: tools/outside-ai.py's lock() reads who draws.
        keep(subject, {"words": words, "by": company.split("-")[0], "session": n, "site": site, "page": at, "way": prototype_asked.RECIPE})
        if why := boots(row, by):
            undo(why)
        prototypes.hold(n, subject)
        said.append((subject, n, f"Session {n}, {ais.COMPANIES[company.split('-')[0]]}, draws {subject} from my words, after "
                     f"{round(time.time() - began)} seconds. {'Today is kept, from ' + site + ':' + at if site else 'No Today was kept'}."))
    return said


def takes_over(subject: str, n: str) -> None:
    """Session N now draws SUBJECT, its drawer closed."""
    prototypes.hold(n, subject)
    keep(subject, {**prototype_asked.asked(subject), "session": n, "by": ais.company(registry.entries().get(n))})


def building(subject: str) -> str:
    """The running session a lock-in already started on SUBJECT, or ""."""
    n = prototype_asked.asked(subject).get("builder", "")
    return n if n and (registry.reserved(n) or registry.pid_of(registry.entries().get(n) or {}, registry.claude_records())) else ""


def builder(subject: str, pick: str, by: str = "") -> tuple:
    """Take a number for the one fresh Claude session that builds PICK, as g1/v1 · A: look 2: its launch row, and why none."""
    if n := building(subject):
        return {}, f"Session {n} builds {subject} already."
    row = seat(f"{subject} build", by)
    if not row:
        return {}, "No number is free."
    row.update(work=CLAUDE_WORK, message=to_build(subject, pick, row["n"]))
    launch.take_row(row)
    keep(subject, {**prototype_asked.asked(subject), "builder": row["n"]})
    return row, ""


def to_build(subject: str, pick: str, n: str) -> str:
    """What session N is told once I lock PICK, from the hold to the prototype's end."""
    drew = prototype_asked.asked(subject).get("session", "")
    runs = drew and registry.pid_of(registry.entries().get(drew) or {}, registry.claude_records())
    return (
        f"I locked a look of my prototype {subject}: {pick}. You build it, alone. First run `python3 .claude/tools/prototype.py "
        f"hold {n} {subject}`, then the skill `prototype-lock-in` with exactly `{pick}`, to its last step: my lock-in is my yes "
        f"to the build. What I asked for is in code/prototypes/{subject}/{prototype_asked.ASK}, and what I said of each round in "
        f"{prototypes.NOTES} beside it, when I said any. "
        + (f"Session {drew} drew it. Once you hold the lock-in, and its copy of my code when it made one, run `/9-stop {drew}`. " if runs else "")
        + "Done when: the look I locked is live, its changed test files pass, and the prototype is removed · 60 minutes.")


def built(subject: str, row: dict) -> str:
    """Start the builder ROW holds: why it did not start, or ""."""
    why = boots(row)
    if why:
        keep(subject, {k: x for k, x in prototype_asked.asked(subject).items() if k != "builder"})
    return why
