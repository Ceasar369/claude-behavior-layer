#!/usr/bin/env python3
"""models.py — every model a session can launch on, read from Claude Code's own catalog."""
# No list here is kept by hand: the catalog comes from two places, the served one laid over the binary's.
# Served: the catalog Claude Code keeps in each account's folder, cache/model-catalog/*-cc.json (newest file read).
# Binary: the claude the PATH finds, then ~/.local/bin/claude; from 2.1.339 it holds no text catalog and parse() finds none.
# What both give is kept in .claude/state/models/catalog.json, so a model the served catalog dropped keeps its name for old transcripts.
# With nothing ever kept, a family is passed on as itself: --model opus takes Claude Code's own newest Opus.
# A process looks again at most every LOOK seconds: 1100 asks a model's name hundreds of times a draw.
# Stays on Python 3.9: lib/accounts.py imports it, and memory-guard.py imports that.

import glob
import json
import mmap
import os
import re
import shutil
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FILE = os.path.join(ROOT, ".claude", "state", "models", "catalog.json")
# Where a hook looks when its PATH is too thin to find claude.
BINARY = os.path.expanduser("~/.local/bin/claude")
# The window Claude Code gives a model it does not know.
WINDOW = 200_000
# How long the catalog in hand is answered before the binary and the served
# catalog are looked at again, in seconds.
LOOK = 10.0

# The catalog in hand, and what it was read from: its binary, and its served file and that file's time.
KEPT: dict = {}
# When the catalog in hand was last looked at, by time.monotonic().
LOOKED = [0.0]

# The catalog, as Claude Code's minifier writes it: an object literal. A
# string is kept whole, a bare key is quoted, and !0, !1 and void 0 are
# JSON's true, false and null.
TOKEN = re.compile(r'("(?:[^"\\]|\\.)*")|([A-Za-z_$][\w$]*)(?=:)|!0|!1|void 0|(?<=[:,\[])(-?)\.(?=\d)')


def jsonify(js: str) -> str:
    def one(m):
        if m.group(1):
            return m.group(1)
        if m.group(2):
            return f'"{m.group(2)}"'
        if m.group(3) is not None:
            return m.group(3) + "0."
        return {"!0": "true", "!1": "false"}.get(m.group(0), "null")
    return TOKEN.sub(one, js)


def parse(path: str) -> dict:
    """The catalog inside binary `path`, kept to what this layer reads; raises when it is not there."""
    with open(path, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        end = data.find(b"latest_per_family:{")
        start = data.rfind(b"models:[{id:", 0, end)
        close = data.find(b"}", end)
        if min(end, start, close) < 0:
            raise ValueError("no catalog")
        raw = json.loads(jsonify("{" + data[start:close + 1].decode() + "}"))
    ids = {m["id"]: (m.get("provider_ids") or {}).get("first_party") or m["id"] for m in raw["models"]}
    return {"binary": path,
            "models": [{"id": ids[m["id"]], "family": m.get("family", ""),
                        "name": m.get("display_name") or ids[m["id"]],
                        "window": int((m.get("context") or {}).get("window") or WINDOW)}
                       for m in raw["models"]],
            "latest": {k: ids.get(v, v) for k, v in raw["latest_per_family"].items()}}


def binary() -> str:
    """The claude a launch runs: the one the PATH finds, then BINARY; empty when neither is there."""
    found = shutil.which("claude") or BINARY
    return found if os.path.exists(found) else ""


def served() -> list:
    """The newest served catalog of every account's folder: [path, time written], ["", 0.0] when none."""
    import accounts  # here, since accounts imports this module
    best = ["", 0.0]
    for folder in accounts.FOLDERS:
        for f in glob.glob(os.path.join(folder, "cache", "model-catalog", "*-cc.json")):
            try:
                at = os.path.getmtime(f)
            except OSError:
                continue
            if at > best[1]:
                best = [f, at]
    return best


def laid(kept: dict, path: str) -> dict:
    """`kept`, the served catalog at `path` laid over it; `kept` alone when `path` cannot be read."""
    try:
        with open(path) as f:
            config = json.load(f)["catalog"]["config"]
        models = [{"id": m["id"], "family": str(m.get("short_name") or "").lower(),
                   "name": m.get("name") or m["id"],
                   "window": int((m.get("runtime") or {}).get("max_input_tokens") or WINDOW)}
                  for m in config["models"]]
        latest = {k: v["default"] for k, v in config["provider_alias_targets"].items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return kept
    ids = {m["id"] for m in models}
    return {**kept, "models": models + [m for m in kept.get("models", []) if m["id"] not in ids],
            "latest": {**kept.get("latest", {}), **latest}}


def catalog() -> dict:
    """Claude Code's catalog: the served one laid over the binary's."""
    now = time.monotonic()
    if KEPT and 0 <= now - LOOKED[0] < LOOK:
        return KEPT
    LOOKED[0] = now
    path = os.path.realpath(binary() or BINARY)
    source = served()
    if KEPT.get("read") == [path, *source]:
        return KEPT
    try:
        with open(FILE) as f:
            kept = json.load(f)
    except (OSError, ValueError):
        kept = {}
    got = kept if kept.get("binary") == path else None
    if got is None:
        try:
            got = parse(path)
        except (OSError, ValueError, KeyError, TypeError, UnicodeDecodeError):
            # Read once per binary: otherwise each lookup reads 307 MB again.
            got = {**(kept or {"models": [], "latest": {}}), "binary": path}
    if source[0]:
        got = laid(got, source[0])
    if got != kept:
        # Two processes may write at once. Each writes its own copy.
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        fresh = f"{FILE}.{os.getpid()}.new"
        with open(fresh, "w") as f:
            json.dump(got, f, indent=1)
            f.write("\n")
        os.replace(fresh, FILE)
    KEPT.clear()
    KEPT.update(got, read=[path, *source])
    return KEPT


def entry(model: str) -> dict:
    return next((m for m in catalog()["models"] if m["id"] == model), {})


def family(model: str) -> str:
    """A model's family. A family is its own. Empty when Claude Code knows neither."""
    return model if model in catalog()["latest"] else entry(model).get("family", "")


def newest(value: str) -> str:
    """The newest model of `value`'s family, `value` being a family or any model of it; else `value`."""
    return catalog()["latest"].get(family(value)) or value


def name(model: str) -> str:
    """A model's name as people read it: Opus 5.5."""
    return entry(model).get("name") or model


def window(model: str) -> int:
    return entry(model).get("window") or WINDOW


def families() -> list:
    """Each family's newest model, as (family, model), in the catalog's order."""
    return list(catalog()["latest"].items())
