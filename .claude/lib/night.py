#!/usr/bin/env python3
"""night.py — my night: the goodnight I said, kept from its message until my own next one, to any session."""
# hooks/turn-reminder.py hands hear() each message a session gets. .claude/skills/team-drive/goodnight.md is the rule.
# A line another session typed starts no night and ends none: lib/typist.py keeps whose each line is.

import json
import os
import re
import time

import registry
import transcripts
import typist

RULE = ".claude/skills/team-drive/goodnight.md"
TOLD = f"I go to sleep → read `{RULE}` now, and do your step. Then go on with your work."
ENDED = ("This message of mine ended my night. Say so in one line, and that saying goodnight again starts it anew. "
         "My night report: {}.")
MAYBE = ("These words name my sleep, and started no night. They mean I sleep now → your move asks me to type "
         "\"Goodnight.\". Otherwise say nothing of it.")
REPORT = "explanations/night-report.md"
# My night lead's command is typed as I go to sleep: it neither starts a night nor ends one.
NIGHT_LEAD = "/night-lead"

# My words saying I go to sleep now: goodnight opening a clause, or "I'm going to sleep" anywhere in one.
OPENS = r"^\s*(?:(?:ok(?:ay)?|alright|all right|well|so|now|and|but|then|perfect|great|thanks|thank you|have a)\s+)*"
# What follows and says later, or names the word alone.
LATER = (r"(?!\s*\(|\s+(?:once|soon|later|when|if|after|before|unless|at\s+\d|in\s+(?:an?|\w+)\s+hours?"
         r"|of|is|was|rule|fix|reaches|message)\b)")
TO_BED = r"(?:going|heading|off)\s+to\s+(?:sleep|bed)\b"
SLEEP = re.compile(
    rf"{OPENS}(?:good ?night\b|{TO_BED}){LATER}"
    r"|\bI(?:['’]?m|['’]?ll|\s+am|\s+will)?(?:\s+(?:now|just|really|also|gonna|gotta|going to|about to|need to|have to|got to|must|should|want to))*"
    rf"\s+(?:go\s+to\s+(?:sleep|bed)\b|{TO_BED}|sleeping\b|sleep(?=\s+now)){LATER}", re.I)
# What makes the words after it no goodnight yet.
NOT_YET = re.compile(r"\b(?:if|when|whenever|once|before|until|after|unless|while)\b", re.I)
# Any word of my sleep, said now or not.
NAMED = re.compile(r"\bgood ?night\b(?!\s*\()|\bto (?:sleep|bed)\b", re.I)
PUSH = re.compile(r"\bpush\b", re.I)
NO = re.compile(r"\b(?:no|not|never|nor|without|nothing|dont)\b|n['’]t\b", re.I)

# Seconds a line kept before my night may still wait in its reader's queue.
QUEUED = 3600
# Two lines typed this many seconds apart reach their reader mixed, and match neither.
MIXED, LATELY = 3, 30
# A seat's kept lines start at its claim: this soon after, a line kept nowhere may be another session's.
CLAIMED = 15


def says(words: str) -> bool:
    """Whether WORDS say I go to sleep now."""
    for sentence in re.findall(r"[^.!?\n]+[.!?]?", words):
        if sentence.endswith("?"):
            continue
        before = ""
        for clause in re.split(r"[,;:—–]", sentence.rstrip(".!")):
            if (hit := SLEEP.search(clause)) and not NOT_YET.search(before + clause[:hit.start()]):
                return True
            before += clause
    return False


def pushes(words: str) -> bool:
    """Whether my goodnight WORDS hold my push word, and nowhere refuse one."""
    yes = False
    for sentence in re.split(r"[.!?\n]+", words):
        no = False
        for clause in re.split(r"[,;:—–]|\bbut\b", sentence):
            # "Never deploy, or push": the no reaches past the comma.
            no = bool(NO.search(clause)) or no and bool(re.match(r"\s*(?:and|or)\b", clause))
            if PUSH.search(clause):
                if no:
                    return False
                yes = True
    return yes


def path() -> str:
    """The file holding my night, beside the sessions folder its seats sit in."""
    return os.path.join(os.path.dirname(registry.WORK), "night", "goodnight.json")


def goodnight() -> dict:
    """My night: {"said": my words, "at": their stamp, "to": the session told}, or {} by day."""
    try:
        with open(path()) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) and got.get("said") and got.get("at") else {}


def heard(nn: str) -> str:
    """The file keeping each line sessions typed into NN that it got since my goodnight: one counts once."""
    # One file a seat: two sessions hearing at once never write the same one, nor bring back a night I ended.
    return os.path.join(os.path.dirname(path()), f"{nn}.heard")


def own(nn: str, words: str, now: float) -> bool | None:
    """Whether I typed WORDS into session NN at NOW, no session, tool or launch; None when nothing tells."""
    ago = lambda s: time.strftime(transcripts.STAMP, time.localtime(now - s))
    since = goodnight().get("at")
    since = time.strftime(transcripts.STAMP, time.localtime(
        (time.mktime(time.strptime(since, transcripts.STAMP)) if since else now) - QUEUED))
    try:
        with open(heard(nn)) as f:
            got = set(f.read().splitlines())
    except OSError:
        got = set()
    kept = [e for e in typist.into(nn) if e["at"] >= since and f"{e['at']} {e['line']}" not in got]
    # The clock's own second: a line kept as it is typed never stamps later than it arrives.
    if by := typist.found(list(kept), words, time.strftime(transcripts.STAMP, time.localtime(now + 1))):
        if by["by"] and "at" in by and goodnight():
            with open(heard(nn), "a") as f:
                f.write(f"{by['at']} {by['line']}\n")
        return not by["by"]
    if str(typist.record(nn).get("claimed") or "9") > ago(CLAIMED):
        return None
    late = [time.mktime(time.strptime(e["at"], transcripts.STAMP)) for e in kept if e["by"] and e["at"] >= ago(LATELY)]
    return None if any(b - a <= MIXED for a, b in zip(late, late[1:])) else True


def hear(nn: str, prompt: str, now: float | None = None) -> str:
    """Keep or end my night by PROMPT, which session NN just got; what that session is told, or ""."""
    now = now or time.time()
    words = transcripts.mine({"type": "user", "message": {"content": prompt}})
    if not nn or not words or words.startswith(NIGHT_LEAD):
        return ""
    night, sleeps = goodnight(), says(words)
    if not night and not sleeps and not NAMED.search(words):
        return ""
    mine = own(nn, words, now)
    if mine is None:
        return MAYBE if sleeps and not night else ""
    if not mine:
        # Passed on, it is told to my advisor and my leads alone.
        return TOLD if night and sleeps and nn in (advisor(), *leads()) else ""
    if sleeps:
        # Said again, it is the same night: what was taken for it stays taken.
        if not night:
            clear()
        said = "\n".join(x for x in (night.get("said"), words) if x)
        registry.write_whole(path(), json.dumps({"said": said, "to": night.get("to") or nn,
                                                 "at": night.get("at") or time.strftime(transcripts.STAMP, time.localtime(now))}) + "\n")
        return TOLD
    if not night:
        return MAYBE
    clear()
    return ENDED.format(", ".join(f"`{r}`" for r in reports(night["at"])) or "none was written")


def clear() -> None:
    """My night's own files, gone."""
    folder = os.path.dirname(path())
    for name in os.listdir(folder) if os.path.isdir(folder) else ():
        try:
            os.remove(os.path.join(folder, name))
        except OSError:
            pass


def reports(since: str) -> list:
    """Each night report my advisor, or each lead with none, wrote since the stamp SINCE."""
    out = []
    for n in [advisor()] if advisor() else leads():
        file = os.path.join(registry.folder(n), REPORT)
        if os.path.isfile(file) and time.strftime(transcripts.STAMP, time.localtime(os.path.getmtime(file))) >= since:
            out.append(os.path.relpath(file, registry.ROOT))
    return out


def running() -> dict:
    """Each seat whose Claude runs, by number."""
    live = registry.claude_records()
    return {n: r for n, r in sorted(registry.entries().items()) if live.get(r.get("session_id")) is not None}


def advisor() -> str:
    """My advisor's seat, running, or "": the lowest one, never a second advisor nor my behaviour lead."""
    import advising  # each of these reaches this module, so it is named at the first ask
    return next((n for n, r in running().items()
                 if advising.first(n, {n: r}) and not advising.lead(str(r.get("title", "")))), "")


def leads() -> list:
    """Each running lead: a team's, a driver of teams, and my behaviour lead."""
    import advising
    import launch
    import plans
    return [n for n, r in running().items() if advising.lead(str(r.get("title", ""))) or launch.driver(n)
            or n[1:] == "0" and plans.plan(n).get("stages")]


def hands(mm: str, nn: str) -> str:
    """The stamp of the goodnight handing lead NN to seat MM, my advisor, or ""."""
    night = goodnight()
    return night["at"] if night and mm == advisor() and nn in leads() else ""
