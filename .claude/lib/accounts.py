#!/usr/bin/env python3
"""accounts.py — this Mac's Claude accounts, and the one a launched session runs under, when none is named."""

# Stays on Python 3.9, as do models.py and project.py: memory-guard.py imports it,
# and launchd runs that on macOS's own /usr/bin/python3, which never moves with Homebrew.
from __future__ import annotations

import fcntl
import json
import os
import re
import subprocess
import sys
import time

import models
import project

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# One list for every project on this Mac: {"accounts": {"1": {"folder", "plan", "name"}}, "chrome": "1"}.
LIST = os.path.expanduser("~/.claude-accounts.json")
# Claude Code's own folder: a session runs under it when CLAUDE_CONFIG_DIR
# names none.
DEFAULT = os.path.expanduser("~/.claude")
# One digit, since an order is typed as 32132, one account to a character.
NUMBER = re.compile(r"[1-9]")
FILE = os.path.join(ROOT, ".claude", "state", "accounts", "order.json")
EFFORT = os.path.join(ROOT, ".claude", "state", "accounts", "effort.json")
# The settings files cannot hold max, so it rides each launch's --effort.
EFFORT_FALLBACK = "max"
MODEL = os.path.join(ROOT, ".claude", "state", "accounts", "model.json")
MODEL_FALLBACK = "opus"
BANS = os.path.join(ROOT, ".claude", "state", "accounts", "bans.json")
RULE = os.path.join(ROOT, ".claude", "state", "accounts", "rule.json")
# The efforts an account's settings.json can keep.
SAVED = ("low", "medium", "high", "xhigh")


def mac(path: str = LIST) -> dict:
    """The list at PATH, kept to what it may hold; one account, 1 in ~/.claude, when none reads."""
    try:
        with open(path) as f:
            got = json.load(f)
    except (OSError, ValueError):
        got = {}
    got = got if isinstance(got, dict) else {}
    raw = got.get("accounts") if isinstance(got.get("accounts"), dict) else {}
    out = {}
    for n, a in sorted(raw.items()):
        folder = a.get("folder") if isinstance(a, dict) else None
        if not (NUMBER.fullmatch(n) and isinstance(folder, str) and folder.startswith(("~", "/"))):
            continue
        folder = os.path.abspath(os.path.expanduser(folder))
        if any(o["folder"] == folder for o in out.values()):
            continue
        out[n] = {"folder": folder, "plan": str(a.get("plan") or ""), "name": str(a.get("name") or "")}
    out = out or {"1": {"folder": DEFAULT, "plan": "", "name": ""}}
    chrome = str(got.get("chrome", ""))
    return {"accounts": out, "chrome": chrome if chrome in out else min(out)}


MAC = mac()
# Every account, by number.
ACCOUNTS = MAC["accounts"]
KNOWN = sorted(ACCOUNTS)
# Each account's folder, where Claude Code keeps its sessions and transcripts.
FOLDERS = tuple(ACCOUNTS[a]["folder"] for a in KNOWN)
# The account that drives my Chrome: tools/chrome.py.
CHROME = MAC["chrome"]
FALLBACK = KNOWN[0]


def changed() -> bool:
    """Whether the list now holds other accounts than this process read."""
    return mac() != MAC


def parse(text: str) -> list | None:
    """An order as I type it, 3 2 1 3 2 or 32132; None when it holds more than accounts."""
    s = re.sub(r"[\s,]+", "", text or "")
    return list(s) if all(c in KNOWN for c in s) else None


def shape(d) -> dict:
    """What the file holds, kept to account numbers and a turn inside the order."""
    # An account the list lacks keeps its place, so a list mended later finds the order whole.
    d = d if isinstance(d, dict) else {}
    raw = d.get("order") if isinstance(d.get("order"), list) else []
    order = [str(a) for a in raw if NUMBER.fullmatch(str(a))]
    try:
        at = int(d.get("next", 0)) % len(order) if order else 0
    except (TypeError, ValueError):
        at = 0
    return {"order": order, "next": at}


def due(d: dict) -> int | None:
    """Where the next launch's turn sits in a shaped order; None when no account is listed."""
    n = len(d["order"])
    return next((i % n for i in range(d["next"], d["next"] + n) if d["order"][i % n] in KNOWN), None)


def read() -> dict:
    """The order as launches take it, and the turn the next one takes."""
    try:
        with open(FILE) as f:
            fcntl.flock(f, fcntl.LOCK_SH)
            d = shape(json.load(f))
    except (OSError, ValueError):
        d = shape({})
    at = due(d)
    if at is None:
        return {"order": [], "next": 0}
    return {"order": [a for a in d["order"] if a in KNOWN],
            "next": sum(a in KNOWN for a in d["order"][:at])}


def write(f, d: dict) -> None:
    f.seek(0)
    f.truncate()
    json.dump(d, f)
    f.write("\n")
    f.flush()


def save(order: list) -> None:
    """Set a new order. Its first account is the next launch's."""
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        write(f, shape({"order": order, "next": 0}))


def take() -> str:
    """The next launch's account; its turn is taken."""
    # The file is locked while a turn is taken, so two launches never take the same one.
    try:
        f = open(FILE, "r+")
    except OSError:
        return FALLBACK
    with f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            d = shape(json.load(f))
        except ValueError:
            return FALLBACK
        at = due(d)
        if at is None:
            return FALLBACK
        write(f, {"order": d["order"], "next": (at + 1) % len(d["order"])})
        return d["order"][at]


def effort() -> str:
    """The effort a launched session starts at, when none is named."""
    import panes  # panes imports this module, so it comes in here
    try:
        with open(EFFORT) as f:
            got = json.load(f).get("effort")
    except (OSError, ValueError, AttributeError):
        got = None
    return got if got in panes.EFFORTS else EFFORT_FALLBACK


def save_effort(level: str) -> None:
    """Set the effort every launch starts at. A level Claude Code refuses is ignored."""
    import panes  # panes imports this module, so it comes in here
    if level not in panes.EFFORTS:
        return
    os.makedirs(os.path.dirname(EFFORT), exist_ok=True)
    with open(EFFORT + ".new", "w") as f:
        json.dump({"effort": level}, f)
        f.write("\n")
    os.replace(EFFORT + ".new", EFFORT)


def model() -> str:
    """The model a launched session starts at, when none is named: the newest of the family set."""
    try:
        with open(MODEL) as f:
            got = json.load(f).get("model")
    except (OSError, ValueError, AttributeError):
        got = None
    return models.newest(got if isinstance(got, str) and re.fullmatch(r"[A-Za-z0-9.-]+", got)
                         else MODEL_FALLBACK)


def save_model(name: str) -> None:
    """Set the family every launch starts on; a name `--model` cannot take is ignored."""
    if not re.fullmatch(r"[A-Za-z0-9.-]+", name or ""):
        return
    os.makedirs(os.path.dirname(MODEL), exist_ok=True)
    with open(MODEL + ".new", "w") as f:
        json.dump({"model": models.family(name) or name}, f)
        f.write("\n")
    os.replace(MODEL + ".new", MODEL)


def rule() -> dict:
    """My account rule, as launches read it: {"opus": {"high": "2"}}."""
    # An account the list lacks is left out, so its launches take the order's next.
    try:
        with open(RULE) as f:
            got = json.load(f)
    except (OSError, ValueError):
        got = {}
    return {str(family): {str(effort): str(a) for effort, a in per.items() if str(a) in KNOWN}
            for family, per in (got.items() if isinstance(got, dict) else ()) if isinstance(per, dict)}


def ruled(name: str, effort: str) -> str:
    """The account my rule gives a launch on model NAME at EFFORT; empty when I set none."""
    return rule().get(models.family(name) or name, {}).get(effort, "")


def save_rule(family: str, effort: str, account: str) -> None:
    """Set the account FAMILY takes at EFFORT; no account clears it."""
    if account and account not in KNOWN:
        return
    os.makedirs(os.path.dirname(RULE), exist_ok=True)
    with open(RULE, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        try:
            got = json.load(f)
        except ValueError:
            got = {}
        got = got if isinstance(got, dict) else {}
        per = got.get(family) if isinstance(got.get(family), dict) else {}
        per = {**{k: v for k, v in per.items() if k != effort}, **({effort: account} if account else {})}
        write(f, {**{k: v for k, v in got.items() if k != family}, **({family: per} if per else {})})


def bans() -> dict:
    """Each model family's banned accounts, as launches read them: {"fable": ["2"]}."""
    try:
        with open(BANS) as f:
            got = json.load(f)
    except (OSError, ValueError):
        got = {}
    return {str(family): sorted({str(a) for a in on if str(a) in KNOWN})
            for family, on in (got.items() if isinstance(got, dict) else ()) if isinstance(on, list)}


def banned(name: str, account: str) -> bool:
    """Whether model NAME, a family or any model of it, is banned on ACCOUNT."""
    return str(account) in bans().get(models.family(name) or name, [])


def save_ban(family: str, account: str, on: bool) -> None:
    """Ban FAMILY on ACCOUNT, or lift it. An account the list lacks is ignored."""
    if account not in KNOWN:
        return
    os.makedirs(os.path.dirname(BANS), exist_ok=True)
    with open(BANS, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        try:
            got = json.load(f)
        except ValueError:
            got = {}
        got = got if isinstance(got, dict) else {}
        old = got.get(family)
        now = {str(a) for a in old} if isinstance(old, list) else set()
        now = sorted(now | {account} if on else now - {account})
        write(f, {**{k: v for k, v in got.items() if k != family}, **({family: now} if now else {})})


def logins() -> dict:
    """Each account's login, by uuid: {"<uuid>": ("2", "me@example.com")}."""
    # A Chrome extension and the desktop app name a login only by its uuid.
    out = {}
    for n in KNOWN:
        who = login(n).get("oauthAccount") or {}
        if who.get("accountUuid"):
            out[who["accountUuid"]] = (n, who.get("emailAddress", ""))
    return out


def login_file(account: str) -> str:
    """Account ACCOUNT's .claude.json: in ~ for Claude Code's own folder, else inside the folder."""
    folder = ACCOUNTS[account]["folder"]
    return os.path.expanduser("~/.claude.json") if folder == DEFAULT else os.path.join(folder, ".claude.json")


def login(account: str) -> dict:
    """What account ACCOUNT's .claude.json holds, {} when it cannot be read."""
    try:
        with open(login_file(account), encoding="utf-8") as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def settings_file(account: str) -> str:
    """Account ACCOUNT's settings.json, in its folder."""
    return os.path.join(ACCOUNTS[account]["folder"], "settings.json")


def settings(account: str) -> dict | None:
    """What account ACCOUNT's settings.json holds: {} with no file, None when not a JSON object."""
    try:
        with open(settings_file(account)) as f:
            got = json.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        return None
    return got if isinstance(got, dict) else None


SHARED = project.USAGE
_SHARED = [0.0, None]


def shared():
    """What the shared usage reader prints now, or None when this Mac has none or it fails."""
    # One run serves every read within a second.
    if not os.path.isfile(SHARED):
        return None
    if time.time() - _SHARED[0] < 1:
        return _SHARED[1]
    try:
        r = subprocess.run([sys.executable, "-I", SHARED], capture_output=True, text=True, timeout=10)
        got = json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        got = None
    _SHARED[:] = [time.time(), got if isinstance(got, dict) else None]
    return _SHARED[1]


def shared_account(account: str):
    """Account ACCOUNT as the shared reader prints it, or None."""
    got = shared()
    return next((a for a in (got or {}).get("accounts") or [] if str(a.get("n")) == str(account)), None)


def own(account: str) -> dict:
    """Account ACCOUNT's own default, as {"saved": "opus", "model": "claude-opus-5-5", "effort": "xhigh"}."""
    # The shared reader answers first, when this Mac has one.
    mine = (shared_account(account) or {}).get("by_hand")
    if isinstance(mine, dict):
        return {"saved": mine.get("family") or "", "model": mine.get("model") if mine.get("family") else "",
                "effort": mine.get("effort") if mine.get("effort") in SAVED else ""}
    d = settings(account) or {}
    saved = d.get("model") if isinstance(d.get("model"), str) else ""
    base = re.sub(r"\[\w+\]$", "", saved)
    model = models.newest(base) if base in dict(models.families()) else base
    per = d.get("modelSettings") if isinstance(d.get("modelSettings"), dict) else {}
    kept = per.get(model) if isinstance(per.get(model), dict) else {}
    return {"saved": saved, "model": model,
            "effort": kept.get("effortLevel") if kept.get("effortLevel") in SAVED else ""}


def save_own(account: str, family: str = "", effort: str = "") -> None:
    """Set account ACCOUNT's own default model, as a family, or the effort kept for its model."""
    # A file that is not a JSON object is never written, nor an effort before a model is saved.
    if account not in KNOWN:
        return
    if shared_account(account) is not None:
        for flag, value in (("--model", family), ("--effort", effort)):
            if value:
                subprocess.run([sys.executable, "-I", SHARED, "set", account, flag, value],
                               capture_output=True, timeout=10)
        _SHARED[0] = 0.0
        return
    d = settings(account)
    if d is None:
        return
    if family:
        if family not in dict(models.families()):
            return
        d["model"] = family
    if effort:
        at = own(account)["model"]
        if effort not in SAVED or not at:
            return
        per = d.get("modelSettings") if isinstance(d.get("modelSettings"), dict) else {}
        per[at] = {**(per[at] if isinstance(per.get(at), dict) else {}), "effortLevel": effort}
        d["modelSettings"] = per
    path = settings_file(account)
    try:
        mode = os.stat(path).st_mode & 0o777
    except OSError:
        mode = 0o600
    # Written as Claude Code writes it, beside it, then swapped in whole.
    fresh = f"{path}.{os.getpid()}.new"
    with open(fresh, "w") as f:
        json.dump(d, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.chmod(fresh, mode)
    os.replace(fresh, path)
