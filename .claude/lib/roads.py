"""roads.py — where each road a save feeds last stands: behaviour, almanac, code."""

import glob
import json
import os
import re
import subprocess
import sys
import time

import project
import registry

# Each road keeps its own last word, so a red on one never holds another.
# Files here: <road>.json {"at", "commit", "red", "said"}, lacks.json {<road>: saves lacked},
# night.json (the night run's word), answers.json (co-founder answers waiting), stale.json (flows with a stale box).
# A draw of 1100 starts no program, so it reads these counts, never git.
STATE = os.path.join(registry.ROOT, ".claude", "state", "roads")
# Each road in the rail's order: its word, and the folders whose saves it
# lacks. The server lacks every save.
ROADS = {"behaviour": ("Behaviour", (".claude", "knowledge")),
         "almanac": ("Almanac", ("code/almanac",)),
         "server": ("Server", ())}
# Each deploy's own folder, its after.json naming the commit my server runs.
DEPLOYS = os.path.join(registry.ROOT, ".claude", "state", "deploy")
# The hour the night's word is due: nightly.yml starts at 03:17, and takes minutes.
NIGHT_DUE = 4


def kept(road: str, commit: str, red: bool, said: str) -> None:
    """One road's last word, written whole."""
    registry.write_whole(os.path.join(STATE, f"{road}.json"), json.dumps(
        {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "commit": commit, "red": red, "said": said}) + "\n")


def last(road: str) -> dict:
    """One road's last word, or {} before its first publish."""
    try:
        with open(os.path.join(STATE, f"{road}.json")) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def server() -> dict:
    """The commit my server runs, and when its deploy ended; {} with no deploy kept."""
    for after in sorted(glob.glob(os.path.join(DEPLOYS, "*", "after.json")), reverse=True):
        try:
            with open(after) as f:
                commit = json.load(f).get("commit", "")
        except (OSError, ValueError):
            continue
        if commit:
            return {"commit": commit, "at": time.strftime("%Y-%m-%d %H:%M:%S",
                                                          time.localtime(os.path.getmtime(after)))}
    return {}


def lacks(commit: str, folders: tuple):
    """How many saves since `commit` touch `folders`, every save with none; None when git cannot say."""
    r = subprocess.run(["git", "-C", registry.ROOT, "rev-list", "--count", f"{commit}..{project.BRANCH}",
                        "--", *folders], capture_output=True, text=True)
    return int(r.stdout) if r.returncode == 0 and r.stdout.strip().isdigit() else None


def counted() -> None:
    """Each road's saves behind, by git, written whole for the rail to read."""
    got = {}
    for road, (_, folders) in ROADS.items():
        commit = (server() if road == "server" else last(road)).get("commit")
        if commit:
            got[road] = lacks(commit, folders)
    registry.write_whole(os.path.join(STATE, "lacks.json"), json.dumps(got) + "\n")


def behind() -> dict:
    """Each road's saves behind, as counted() last kept them."""
    try:
        with open(os.path.join(STATE, "lacks.json")) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def saves(n: int) -> str:
    return "No save behind." if n == 0 else f"{n} save{'' if n == 1 else 's'} behind."


def night_file() -> str:
    """The file holding the night run's last word, push-watch.py's."""
    return os.path.join(STATE, "night.json")


def night() -> dict:
    """The night run's last word, or {} before its first read."""
    try:
        with open(night_file()) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def keep_night(word: dict) -> None:
    registry.write_whole(night_file(), json.dumps({**word, "at": time.strftime("%Y-%m-%d %H:%M:%S")}) + "\n")


def night_line(word: dict | None = None, now=None) -> str:
    """The night run's one line, as the rail and the advisor's morning say it."""
    # Past NIGHT_DUE, an older day's word is said as old: GitHub may start none. A red stays until cleared.
    w = night() if word is None else word
    if w.get("state") == "red":
        return f"Night run: red: {w.get('said')}. Deploys pause until a fix reads green."
    now, day = now or time.localtime(), w.get("at", "")[:10]
    if day and now[3] >= NIGHT_DUE and day < time.strftime("%Y-%m-%d", now):
        return f"Night run: none read since {day}."
    if w.get("state") == "green":
        return f"Night run: green, {w['said']}." if w.get("said") else f"Night run: green, on {w.get('commit', '')[:8]}."
    if w.get("state") == "skipped":
        return "Night run: skipped, no code changed."
    return "Night run: not read yet."


# How often 1100 asks GitHub for my co-founder's answers, in seconds. Longer hid an answer from me.
ASK_EVERY = 300


def answers_file() -> str:
    return os.path.join(STATE, "answers.json")


def stale_file() -> str:
    return os.path.join(STATE, "stale.json")


def stale_flows(printed: str) -> int:
    """The flows holding a stale box, in what the almanac's stale.ts printed; walks and the Stack are left out."""
    keys = {line.strip().partition(" · ")[0] for line in printed.splitlines() if line.startswith("  ")}
    return len({k for k in keys if k and not k.startswith(("walk-", "stack"))})


def recount() -> None:
    """The flows whose cited code changed since their check, counted by the almanac's stale.ts and kept."""
    # It takes seconds, so the ship starts it unwatched. A failed count keeps the last one.
    tool = os.path.join(registry.ROOT, "code", "almanac", "tools", "stale.ts")
    try:
        said = subprocess.run(["node", tool], cwd=registry.ROOT, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return
    if said.returncode == 0:
        n = stale_flows(said.stdout)
        # Its last line, "N drawn, never checked: …", names the flows no check read.
        never_line = re.search(r"^(\d+) drawn, never checked:", said.stdout, re.M)
        registry.write_whole(stale_file(), json.dumps({
            "stale": n, "never": int(never_line.group(1)) if never_line else 0,
            "at": time.strftime("%Y-%m-%d %H:%M:%S")}) + "\n")


def keep_answers(n: int) -> None:
    """How many of my co-founder's answers wait, not yet folded, kept whole."""
    registry.write_whole(answers_file(), json.dumps({"waiting": n, "at": time.strftime("%Y-%m-%d %H:%M:%S")}) + "\n")


def waiting() -> int:
    """The answers waiting, as last kept. 0 before the first asking."""
    try:
        with open(answers_file()) as f:
            return int(json.load(f).get("waiting") or 0)
    except (OSError, ValueError, AttributeError, TypeError):
        return 0


def stale(field: str = "stale") -> int:
    """The flows holding a stale box, as last counted; 0 before the first count."""
    try:
        with open(stale_file()) as f:
            return int(json.load(f).get(field) or 0)
    except (OSError, ValueError, AttributeError, TypeError):
        return 0


def ask() -> None:
    """1100's own thread, never a draw's: every ASK_EVERY seconds, almanac-answers.py keeps the answers' count."""
    # No file carries a push to GitHub, so this asks. A failed asking keeps the last count.
    tool = os.path.join(registry.ROOT, ".claude", "tools", "almanac-answers.py")
    while True:
        try:
            subprocess.run([sys.executable, tool, "list"], capture_output=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired):
            pass
        time.sleep(ASK_EVERY)


def stand() -> list:
    """Each road for the rail, in order: name, word, colour, saves lacked, and the line a press says."""
    # Red means it needs me; a red night run turns the server red.
    out, counts = [], behind()
    for road, (word, _) in ROADS.items():
        got = server() if road == "server" else last(road)
        if not got.get("commit"):
            done = "deployed" if road == "server" else "published"
            out.append({"road": road, "word": word, "colour": "red", "lacks": None,
                        "facts": [(done.capitalize(), "never")], "why": "", "line": f"{word}: never {done} yet."})
            continue
        n = counts.get(road)
        late = saves(n) if isinstance(n, int) else "Saves behind: unknown."
        at, sha, red = got.get("at", "")[11:16], got["commit"][:8], ""
        if road == "server":
            line = f"{word}: runs {sha}, deployed at {at}. {late}"
            facts = [("Deployed", at), ("Runs", sha)]
        elif got.get("red"):
            why = got.get("said", "").partition(": ")[2].rstrip(":. ")
            line = f"{word}: red at {at}. {why}. {late}"
            facts, red = [("Refused", at)], f"{why}."
        else:
            line = f"{word}: published at {at}, from {sha}. {late}"
            facts = [("Published", at), ("From", sha)]
        wait = waiting() if road == "almanac" else 0
        if wait:
            line = f"{line} {wait} answer{'' if wait == 1 else 's'} of my co-founder's wait, not yet folded."
        drift = stale() if road == "almanac" else 0
        if drift:
            line = f"{line} {drift} flow{'' if drift == 1 else 's'} cite stale code, changed since checked."
        colour = "red" if got.get("red") or n or wait or drift else "green"
        if road == "server" and night().get("state") == "red":
            colour, line, red = "red", f"{line} {night_line()}", night_line()
        out.append({"road": road, "word": word, "colour": colour, "lacks": n, "facts": facts, "why": red, "line": line})
    return out


def heard() -> list:
    """Every file whose write moves a road."""
    return [STATE, *(os.path.join(STATE, f"{r}.json") for r in (*ROADS, "lacks", "night", "answers", "stale")),
            DEPLOYS]
