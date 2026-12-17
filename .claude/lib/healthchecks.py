#!/usr/bin/env python3
"""healthchecks.py — Healthchecks.io's checks, read for System's Sites table."""
# No file carries Healthchecks.io's state, so this is a timer: one read-only API call a minute, well under its 100 a minute.
# The key, HEALTHCHECKS_READ_KEY in ~/.project-setup/healthchecks.env, is never printed, kept or shown.
# A read-only key never returns a check's ping link, only unique_key: the SHA-1 of the first 16 characters of
# its UUID, hyphens dropped. The links sit on this Mac (uptime.env, prune.env, log-copies.env), so this Mac derives
# each link's key and a check whose key matches takes its link's name. Neither a link nor a UUID leaves this module.
# A backend's own link, UPTIME_LINK_MAIN_MACHINE, names its site, SITE; every other check lands in Other checks.

from __future__ import annotations

import calendar
import hashlib
import json
import os
import re
import time
import traceback
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FILE = os.path.join(ROOT, ".claude", "state", "healthchecks", "checks.json")
SETUP = os.path.expanduser("~/.project-setup")
KEY_FILE = os.path.join(SETUP, "healthchecks.env")
LINK_FILES = ("uptime.env", "prune.env", "log-copies.env")
API = "https://healthchecks.io/api/v3/checks/"
# Healthchecks.io's states, and what System shows for each.
STATES = {"up": "up", "grace": "late", "down": "down", "new": "new", "paused": "paused"}
# A backend's own link names its site: UPTIME_LINK_MAIN_MACHINE is the
# Main machine's Backend row.
SITES = ("Main machine", "Second machine", "Admin console", "Shop console")
SITE = {"UPTIME_LINK_" + s.upper().replace(" ", "_"): s for s in SITES}
LINK = re.compile(r"UPTIME_LINK_[A-Z_]+|[A-Z_]+_LINK")
UUID = re.compile(r"[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}", re.I)


def env(path: str) -> dict:
    """Each KEY=value line of an env file. A missing file is none."""
    found = {}
    try:
        with open(path) as f:
            for line in f:
                key, sep, value = line.strip().partition("=")
                if sep and not key.startswith("#"):
                    found[key.strip()] = value.strip().strip('"')
    except OSError:
        pass
    return found


def key_of(link: str) -> str:
    """The unique_key Healthchecks.io gives the check behind LINK, or ""."""
    got = UUID.search(link or "")
    return hashlib.sha1(got.group(0).replace("-", "").lower()[:16].encode()).hexdigest() if got else ""


def names() -> dict:
    """Each link's derived key, by the name its link file gives it."""
    out = {}
    for file in LINK_FILES:
        for name, link in env(os.path.join(SETUP, file)).items():
            # Only a link: those files hold other keys too.
            if LINK.fullmatch(name) and (k := key_of(link)):
                out[k] = name
    return out


def checked(answer) -> list:
    """Healthchecks.io's answer, kept to what System shows: name, state, last ping as an epoch or 0, and key."""
    out = []
    for c in (answer.get("checks") if isinstance(answer, dict) else None) or []:
        if not isinstance(c, dict) or not isinstance(c.get("unique_key"), str):
            continue
        last = c.get("last_ping")
        # Healthchecks.io's times are UTC, as 2026-12-11T17:45:00+00:00.
        try:
            when = calendar.timegm(time.strptime(last[:19], "%Y-%m-%dT%H:%M:%S")) if isinstance(last, str) else 0
        except ValueError:
            when = 0
        out.append({"name": str(c.get("name") or c.get("slug") or "unnamed"),
                    "state": STATES.get(str(c.get("status")), "new"), "last": when, "key": c["unique_key"]})
    return out


def keep(d: dict) -> None:
    """Write the file whole, so no reader meets half of it."""
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    temp = FILE + ".tmp"
    with open(temp, "w") as f:
        json.dump(d, f)
    os.replace(temp, FILE)


def read_once() -> None:
    """Ask Healthchecks.io once, and keep what it answered, or why not; a failed read keeps the last checks."""
    key = env(KEY_FILE).get("HEALTHCHECKS_READ_KEY", "")
    last = kept()
    if not key:
        keep({**last, "error": "no key"})
        return
    try:
        ask = urllib.request.Request(API, headers={"X-Api-Key": key})
        with urllib.request.urlopen(ask, timeout=10) as r:
            checks = checked(json.load(r))
    except Exception as e:
        keep({**last, "error": f"no answer: {type(e).__name__}"})
        return
    keep({"read": int(time.time()), "checks": checks, "error": ""})


def watch(every: int = 60) -> None:
    """1100's Healthchecks.io timer, for good: one read each `every` seconds."""
    while True:
        try:
            read_once()
        except Exception:
            traceback.print_exc()
        time.sleep(every)


def kept() -> dict:
    """The last read: {"read": epoch, "checks": [...], "error": ""}."""
    try:
        with open(FILE) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {"read": 0, "checks": [], "error": "never read"}
    return got if isinstance(got, dict) else {"read": 0, "checks": [], "error": "never read"}


def placed() -> tuple:
    """The kept checks, placed: ({site label: check}, [every other check], the read's error, when it was read)."""
    d, by = kept(), names()
    sites, others = {}, []
    for c in d.get("checks") or []:
        site = SITE.get(by.get(c.get("key"), ""))
        if site:
            sites[site] = c
        else:
            others.append(c)
    return sites, others, str(d.get("error") or ""), int(d.get("read") or 0)
