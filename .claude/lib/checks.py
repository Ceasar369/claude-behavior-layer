#!/usr/bin/env python3
"""checks.py — the check a session's verdict passes before it lands under my name."""
# A feedback is always checked. An agree is checked once I spoke since the wave:
# with no words of mine, it sets no limit and reverses nothing.
# A result counts while it carries its brief's digest: a line of mine typed since changes the digest,
# so my answer joins the next check.

import glob
import hashlib
import os
import re
import time

import registry
import sentences
import transcripts
import typist
from project import DOCS

CHECKER = "verdict-checker"
FLOWS = os.path.join("code", "almanac", "flows")

PASSED, FLAGGED = "PASSED", "FLAGGED"
# A line the helper found, in its result: where it sits, then the line itself.
FOUND = re.compile(r'^-\s*(\S+?):(\d+)\s*·\s*"(.+)"')
# What the helper looked for, then the files it searched for it.
SEARCHED = re.compile(r"^-\s*Searched: \S.* · \S")
# The lines of mine a brief carries at most, newest kept.
SAID = 20
# The found lines a placed verdict shows at most.
SHOWN = 4
# What a passed verdict shows when its check found no ruled line: a wrong verdict passed with none found.
UNBACKED = "Its check found no ruled line."


def needed(verdict: str, said: list) -> bool:
    return verdict == "feedback" or bool(said)


def loaded(by: str) -> bool:
    """Whether session BY started after the helper's file was written."""
    # Claude Code loads an agent at a session's start, so an older session cannot launch it.
    try:
        born = os.path.getmtime(os.path.join(transcripts.ROOT, ".claude", "agents", f"{CHECKER}.md"))
    except OSError:
        return False
    claimed = str((registry.entries().get(by) or {}).get("claimed", ""))
    return claimed >= time.strftime(transcripts.STAMP, time.localtime(born))


def spoke(by: str, born: float) -> list:
    """Each line I typed in session BY since the time BORN, as (clock, words)."""
    # A line my page's button typed, or another session typed, is not mine.
    path, _ = transcripts.find(by)
    if not path:
        return []
    since = time.strftime(transcripts.STAMP, time.localtime(born))
    return [(clock, line) for clock, line in typist.mine_since(by, path, since)
            if not sentences.buttoned(line)][-SAID:]


def folder(by: str) -> str:
    return os.path.join(registry.folder(by), "checks")


def named(by: str, nn: str, wave: int, item: str) -> tuple:
    """A verdict's brief and its result, in session BY's folder."""
    stem = os.path.join(folder(by), f"{nn}-wave-{wave}-item-{item}")
    return stem + ".brief.md", stem + ".result.md"


def brief(nn: str, wave: int, title: str, item: str, verdict: str, why: str, words: str, said: list,
          out: str) -> str:
    """The helper's whole brief; its digest covers every line under its head."""
    # Its head names the file its result goes to, OUT: a helper left to name it wrote another.
    body = "\n".join(
        [f"# A verdict to check · session {nn} · wave {wave} · {title}", "",
         "## The item, as its session wrote it", "", item.strip() or "My side note on the whole wave.", "",
         "## What I typed since the wave was written", ""]
        + ([f"- {clock} · {' '.join(line.split())}" for clock, line in said] or ["Nothing."])
        + ["", "## The verdict about to be placed in my name", "", verdict]
        + ([f"why: {' '.join(why.split())}"] if why.strip() else [])
        + [f"> {w}".rstrip() for w in words.split("\n") if words]
        # An agree sets no limit, so its brief names no rulings to hunt: its item may change one, by my own ruling.
        + ([] if verdict == "agree" else
           ["", "## Where my rulings sit", "", f"- {FLOWS}/, each flow's decisions in its .json"]
           + ([f"- {DOCS}, my agreed docs"] if DOCS else [])))
    return f"digest: {hashlib.sha1(body.encode()).hexdigest()[:12]}\nresult: {out}\n\n{body}\n"


def digest(text: str) -> str:
    return text.split("\n", 1)[0].removeprefix("digest: ").strip()


def keep(path: str, text: str) -> None:
    """The brief, written only when it changed: its time is when its verdict or my words last moved."""
    try:
        with open(path) as f:
            if f.read() == text:
                return
    except OSError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    registry.write_whole(path, text)


def waiting(by: str, nn: str, wave: int) -> list:
    """Each brief of this wave, in session BY's folder, that no result answers yet."""
    # The helper is handed their names, and lists no folder.
    out = []
    for path in sorted(glob.glob(os.path.join(folder(by), f"{nn}-wave-{wave}-item-*.brief.md"))):
        with open(path) as f:
            wanted = digest(f.read())
        if not result(path.removesuffix(".brief.md") + ".result.md", wanted)[0]:
            out.append(path)
    return out


def result(path: str, wanted: str) -> tuple:
    """A result's verdict and its lines, or ("", []) when none answers the digest WANTED."""
    try:
        with open(path) as f:
            first, *rest = f.read().strip().split("\n")
    except (OSError, ValueError):
        return "", []
    state, _, held = first.strip().partition(" ")
    looked = [line for line in rest if SEARCHED.match(line.strip())]
    # A result naming nothing searched proves no check: its brief goes to a helper again.
    if state not in (PASSED, FLAGGED) or held.strip() != wanted or not looked:
        return "", []
    return state, [line.rstrip() for line in rest if line.strip() and line not in looked]


def launched(by: str, after: float) -> bool:
    """Whether session BY launched the helper on a brief since the time AFTER."""
    # A result no helper wrote is the session's own word.
    path, _ = transcripts.find(by)
    for d in (transcripts.records(path) if path else []):
        at = transcripts.moment(d)
        for b in (d.get("message") or {}).get("content") or []:
            if (isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Agent"
                    and isinstance(b.get("input"), dict) and b["input"].get("subagent_type") == CHECKER
                    and ".brief.md" in str(b["input"].get("prompt", ""))
                    and at and at.timestamp() >= int(after)):
                return True
    return False


def found(lines: list) -> list:
    """Each line the helper quoted that its file holds at that line, as "path:line · the line"."""
    # A quote no file holds never shows on my page.
    out = []
    for line in lines:
        m = FOUND.match(line.strip())
        if not m:
            continue
        where, at, quote = m.group(1), int(m.group(2)), " ".join(m.group(3).split())
        try:
            with open(os.path.join(transcripts.ROOT, where), errors="ignore") as f:
                held = f.read().split("\n")[at - 1]
        except (OSError, IndexError):
            continue
        if quote.strip('"') in " ".join(held.split()):
            out.append(f"{where}:{at} · {quote}")
    return out[:SHOWN]
