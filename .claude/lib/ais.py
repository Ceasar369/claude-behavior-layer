"""ais.py — every AI a session may run on: its company, its icon, its accounts, and what each has left."""
# A word names one account of one company: claude-1, codex-1, grok, gemini-1.
# A session's record.json keeps its word under `ai`; a record with none is Claude's, on its own `account`.
# Codex's and Gemini's accounts are this Mac's own lists beside Claude's; what each has left comes from accounts.shared().
# An outside session publishes the file Claude Code publishes for its own, RUNS/<pid>.json,
# so every page, pane and number treats it as any session.

import itertools
import json
import os
import re

import accounts

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ICONS = os.path.join(ROOT, ".claude", "pages", "icons")
# Where each running outside session publishes its status file.
RUNS = os.path.join(ROOT, ".claude", "state", "outside-runs")


def build_copy(nn: str) -> str:
    """Where session NN's copy of my code sits, the one place a Codex seat writes code: tools/build-copy.py."""
    return f"{ROOT}-build-{nn}"

# The order I read companies in, everywhere.
COMPANIES = {"claude": "Claude", "codex": "Codex", "gemini": "Gemini", "grok": "Grok"}
LISTS = {"codex": "~/.codex-accounts.json", "gemini": "~/.gemini-accounts.json"}
WORD = re.compile(r"(claude|codex|gemini)-\d|grok")
# What one job takes of a week, in percent. Grok's and Codex's are stand-ins, from a few runs.
JOB = {"codex": 1, "gemini": 25, "grok": 3}
# The one model Gemini and Grok each offer here, as `agy models` and `grok models` print it: its word, its
# name, its efforts, and the effort it starts at. Grok 4.7 takes none.
ONE = {"gemini": ("gemini-4-hydrogen", "Gemini 4 Hydrogen", ["low", "medium", "high", "xhigh"], "medium"),
       "grok": ("grok-4.7", "Grok 4.7", [], "")}
# Work an outside AI takes with no words of mine, by my ruling: its account, model and effort.
# My words name another; protocol-an-outside-ai.md, "With Codex", says when each goes out.
WORK = {"A prototype round": {"ai": "codex-1", "model": "gpt-6.3-astra", "effort": "high",
                              "about": "Drawing and checking each round of a prototype, Mac and phone."}}

_ICON: dict = {}
_COPY = itertools.count(1)


def company(record: dict) -> str:
    """The company behind a session, from its record."""
    word = str((record or {}).get("ai") or "claude")
    return word.split("-")[0] if word.split("-")[0] in COMPANIES else "claude"


def icon(name: str) -> str:
    """A company's own icon, in colour."""
    # Each copy's gradients take ids of their own: a hidden copy's would paint nothing.
    if name not in _ICON:
        with open(os.path.join(ICONS, f"{name}.svg"), encoding="utf-8") as f:
            _ICON[name] = f.read().strip()
    n = next(_COPY)
    return re.sub(r"lobe-icons-[A-Za-z0-9_-]+", lambda m: f"{m.group(0)}-{n}", _ICON[name])


def circle(name: str) -> str:
    """A company's icon in its white circle; .mk is shell.css's."""
    return f'<span class="mk" title="{COMPANIES[name]}">{icon(name)}</span>'


def listed(name: str) -> dict:
    """The outside accounts on this Mac, keyed by the word that launches each."""
    try:
        with open(os.path.expanduser(LISTS[name]), encoding="utf-8") as f:
            rows = json.load(f)["accounts"]
    except (OSError, ValueError, KeyError, TypeError):
        return {}
    out = {}
    for n, row in sorted(rows.items()) if isinstance(rows, dict) else ():
        path = row.get("folder") if isinstance(row, dict) else None
        if not accounts.NUMBER.fullmatch(n) or not isinstance(path, str) or not path:
            continue
        path = os.path.expanduser(path)
        if name == "gemini":
            path = os.path.join(os.path.expanduser("~/.gemini"), path)
        if not os.path.isabs(path) or "\0" in path:
            continue
        start = row.get("start")
        out[f"{name}-{n}"] = {"folder": os.path.realpath(path), "named_only": row.get("named_only") is True,
                              "start": os.path.expanduser(start) if isinstance(start, str) else ""}
    return out


def named_only(word: str) -> bool:
    """Whether this account requires an explicit pick."""
    return listed(word.partition("-")[0]).get(word, {}).get("named_only", False)


def words(name: str, *, automatic: bool = False) -> list:
    """Each account's word of one company, by its number."""
    if name == "grok":
        return ["grok"]
    if name == "claude":
        return [f"claude-{n}" for n in sorted(accounts.KNOWN)]
    return [word for word, row in listed(name).items() if not automatic or not row["named_only"]]


def folder(word: str) -> str:
    """A Codex or Gemini account's folder, as its list names it: the first's for a company's word alone."""
    name, _, n = word.partition("-")
    return listed(name)[f"{name}-{n or '1'}"]["folder"]


def left() -> dict:
    """What each word has left of its week, in percent, and when it starts over: {"codex-1": (92, 1797704603)}."""
    got = accounts.shared() or {}
    rows = [(f"claude-{a.get('n')}", a) for a in got.get("accounts") or []]
    rows += [(a.get("id"), a) for a in (got.get("codexes") or []) + (got.get("agents") or [])]
    out = {}
    for word, a in rows:
        week = a.get("week") or {}
        if word and isinstance(week.get("pct"), (int, float)):
            out[word] = (max(0, round(100 - week["pct"])), week.get("reset") or 0)
    return out


def offers(name: str) -> dict:
    """What a launch may name for one outside company: {"models": [...], "model", "effort"}, strongest first."""
    # Codex's come from its own list, through the shared reader.
    # Gemini's and Grok's tools list theirs too slowly for a page: ONE.
    if name in ONE:
        word, said, efforts, effort = ONE[name]
        return {"models": [(word, said, efforts)], "model": word, "effort": effort}
    codexes = (accounts.shared() or {}).get("codexes") or [{}]
    got = codexes[0].get("settings") or {}
    return {"models": [(m["slug"], m["name"], m["efforts"]) for m in got.get("models") or []],
            "model": got.get("model") or "", "effort": got.get("effort") or ""}


def takes_over() -> str:
    """The account a job naming none starts on, counted in jobs, or "" when none has room."""
    # Claude's is spent last: it never takes one here.
    room = left()
    jobs = {w: room.get(w, (0, 0))[0] / JOB[co] for co in JOB for w in words(co, automatic=True)}
    best = max(jobs, key=jobs.get, default="")
    return best if jobs.get(best, 0) >= 1 else ""


def roomiest(name: str, room: dict | None = None) -> str:
    """The account of one company a launch takes when I name none: the one with most left."""
    room = left() if room is None else room
    mine = words(name, automatic=True)
    return max(mine, key=lambda w: room.get(w, (0, 0))[0], default="")
