#!/usr/bin/env python3
"""project.py — this project's own facts, read from .claude/project.json alone."""

# Standard library only: the memory guard imports this on macOS's own Python 3.9.
import argparse
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Where a dashboard says which project it serves.
ASKED = "/project"
# The shift's file, under the project at a root.
# Outside git: the shift follows what I work on, and /00-sessions-dashboard flip writes it.
SHIFT_FILE = os.path.join(".claude", "state", "ports", "shift.json")
# Read by both /8-ship's commit and the export's close.
TRAILER = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
# verify-docs counts it; behaviour-doctor leaves it out.
STACK = "knowledge/0010-playbook/0015-coding/the-stack/"
ORANGE = "#f26b1f"
# The export's push is the one push the layer's public repository takes.
LAYER = "claude-behavior-layer"
LAYER_URL = f"https://github.com/Ceasar369/{LAYER}.git"
# The layer repository's own files: the export never touches them, nor does an update.
GITHUB = ["guide/", "README.md", "LICENSE", "VALIDATION.md", "docs/", "scripts/", ".github/"]


def read(root: str) -> dict:
    """What the file of the project at ROOT holds. Nothing when it cannot be read."""
    try:
        with open(os.path.join(root, ".claude", "project.json")) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def to_layer(where: str, remote: str = "") -> bool:
    """Whether a git push from WHERE to REMOTE, a name or an address, lands in the layer's public repository."""
    def git(*args: str) -> str:
        try:
            r = subprocess.run(["git", "-C", where, *args], capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            return ""
        return r.stdout.strip() if r.returncode == 0 else ""

    if not remote:  # the remote a bare push takes, in git's own order
        branch = git("symbolic-ref", "--short", "HEAD")
        remote = (git("config", "--get", f"branch.{branch}.pushRemote") or git("config", "--get", "remote.pushDefault")
                  or git("config", "--get", f"branch.{branch}.remote") or "origin")
    return LAYER in (git("remote", "get-url", "--push", "--all", remote) or remote)


def part(d: dict, key: str) -> dict:
    return d[key] if isinstance(d.get(key), dict) else {}


def text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def digits(value) -> list:
    """The digits a list names, 1 to 9. 0 is never a folder, nor a role."""
    return [d for d in value if type(d) is int and 1 <= d <= 9] if isinstance(value, list) else []


def words(value) -> list:
    """A command as its words: a list as it stands, one string as one word."""
    value = [value] if isinstance(value, str) else value
    return [w for w in value if isinstance(w, str) and w] if isinstance(value, list) else []


def servers(value) -> list:
    """Band 00 in the file's order: [(group, [(port, name), ...]), ...]."""
    groups = value.items() if isinstance(value, dict) else []
    return [(group, [(int(port), text(name) or port) for port, name in held.items() if port.isdigit()])
            for group, held in groups if isinstance(held, dict)]


def addresses(value, by: int) -> dict:
    """Each port's https address, as the file names it, the port moved by BY."""
    held = value.items() if isinstance(value, dict) else []
    return {int(port) + by: text(at) for port, at in held if port.isdigit() and text(at).startswith("https://")}


def fixed(root: str):
    """The shift project.json fixes for the project at ROOT, 0 included, else None."""
    got = read(root).get("shift")
    # A project fixed at 0 never flips. Past 50000, a port would pass 65535.
    return got if type(got) is int and 0 <= got <= 50000 else None


def shift(root: str) -> int:
    """The shift every port of the project at ROOT takes: project.json's, else the state file's, else 0."""
    by = fixed(root)
    if by is not None:
        return by
    try:
        with open(os.path.join(root, SHIFT_FILE)) as f:
            got = json.load(f).get("shift")
    except (OSError, ValueError, AttributeError):
        return 0
    return got if type(got) is int and 0 <= got <= 50000 else 0


def moved(command: str, band: list, by: int) -> str:
    """A command with each of band 00's ports moved by BY, whole numbers only."""
    named = sorted({str(p) for _, held in band for p, _ in held}, key=len, reverse=True)
    if not by or not named:
        return command
    return re.sub(r"(?<!\d)(%s)(?!\d)" % "|".join(named), lambda m: str(int(m.group(1)) + by), command)


def database(d: dict) -> dict:
    """The database's port, name and pg_isready. Nothing without a port."""
    if type(d.get("port")) is not int:
        return {}
    return {"port": d["port"], "name": text(d.get("name")) or "Database", "pg_isready": text(d.get("pg_isready"))}


def place(root: str, value) -> str:
    """A folder the file names from ROOT, ~ for my home, by its full path. Empty with none."""
    value = text(value)
    return os.path.normpath(os.path.join(root, os.path.expanduser(value))) if value else ""


def facts(root: str) -> dict:
    """Every fact of the project at ROOT, each fallback in place."""
    got = read(root)
    ports, band, dock, outside = part(got, "ports"), part(got, "band"), part(got, "dock"), part(got, "outside")
    start, docs, workspace = text(band.get("command")), text(got.get("docs")).rstrip("/"), text(dock.get("workspace"))
    by, held = shift(root), servers(band.get("servers"))
    return {
        "name": text(got.get("name")) or os.path.basename(os.path.abspath(root)),
        "branch": text(got.get("branch")) or "work",
        "folders": digits(ports.get("folders")),
        "roles": digits(ports["roles"]) if "roles" in ports else [1, 2],
        "sites": {int(k): digits(v) for k, v in part(ports, "sites").items() if k.isdigit()},
        "shift": by,
        "fixed": fixed(root),
        "band": [(group, [(p + by, n) for p, n in each]) for group, each in held],
        "command": moved(start, held, by),
        "match": moved(text(band.get("match")) or start, held, by),
        "shared": {"match": text(part(band, "shared").get("match")),
                   "names": addresses(part(band, "shared").get("names"), by)},
        "deployed": addresses(band.get("deployed"), by),
        "at_start": words(band.get("at_start")),
        "lists": text(band.get("lists")),
        "database": database(part(got, "database")),
        "docs": docs + "/" if docs else "",
        "editor": words(dock.get("editor")),
        "workspace": os.path.join(root, workspace) if workspace else root,
        "color": text(got.get("color")) if re.fullmatch(r"#[0-9a-fA-F]{6}", text(got.get("color"))) else ORANGE,
        "glyph": text(got.get("glyph")),
        "home": os.path.expanduser(text(got.get("home"))),
        "own": [p.rstrip("/") + "/" for p in words(got.get("own"))],
        "hooks": {event: [h for h in each if isinstance(h, dict) and text(h.get("file"))]
                  for event, each in part(got, "hooks").items() if isinstance(each, list)},
        "usage": os.path.expanduser(text(got.get("usage"))),
        "layer_folder": place(root, outside.get("layer")),
        "references": place(root, outside.get("references")),
        "lanes": words(got.get("lanes")),
        "guards": {folder.rstrip("/"): {"run": text(held.get("run")), "files": words(held.get("files"))}
                   for folder, held in part(got, "guards").items()
                   if isinstance(held, dict) and text(held.get("run")) and words(held.get("files"))},
        "minutes": {**{key: part(got, "minutes").get(key) if type(part(got, "minutes").get(key)) is int else 0
                       for key in ("allowance", "floor")},
                    "since": text(part(got, "minutes").get("since")), "pick": words(part(got, "minutes").get("pick"))},
        "reader": {key: text(part(got, "reader").get(key)) for key in ("host", "about")},
    }


FACTS = facts(ROOT)
NAME, BRANCH = FACTS["name"], FACTS["branch"]
FOLDERS, ROLES, SITES, SHIFT = FACTS["folders"], FACTS["roles"], FACTS["sites"], FACTS["shift"]
FIXED = FACTS["fixed"]
BAND, COMMAND, MATCH = FACTS["band"], FACTS["command"], FACTS["match"]
SHARED, DEPLOYED = FACTS["shared"], FACTS["deployed"]
# The paths band 00 reads only as it starts, each a pattern, and what reads its almanac's lists again with no restart.
AT_START, LISTS = FACTS["at_start"], FACTS["lists"]
DATABASE, DOCS = FACTS["database"], FACTS["docs"]
EDITOR, WORKSPACE = FACTS["editor"], FACTS["workspace"]
USAGE = FACTS["usage"]
COLOR, GLYPH = FACTS["color"], FACTS["glyph"]
HOME, HOOKS, OWN = FACTS["home"], FACTS["hooks"], FACTS["own"]
LAYER_FOLDER, REFERENCES = FACTS["layer_folder"], FACTS["references"]
LANES, GUARDS, MINUTES = FACTS["lanes"], FACTS["guards"], FACTS["minutes"]
READER = FACTS["reader"]


def identity() -> str:
    """What a dashboard answers at ASKED: the project it serves, by name and folder."""
    return json.dumps({"name": NAME, "root": ROOT})


def refusal(port: int) -> str:
    """One sentence when another project's dashboard answers on PORT, else empty."""
    # Unshifted, two projects would share 1100, and each registry hand one port to two sessions.
    import urllib.request
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{port}{ASKED}", timeout=3) as r:
            got = json.loads(r.read().decode())
        name, root = str(got["name"]), str(got["root"])
    except (OSError, ValueError, KeyError, TypeError):
        return ""  # a server naming no project is never refused: the sentence must name one
    if os.path.realpath(root) == os.path.realpath(ROOT):  # two folders are two projects, whatever their names
        return ""
    return (f"Refused: {name} already answers on {port}, from {root}. One project runs at a time: "
            "type /00-sessions-dashboard stop there first.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Print the facts of the project at ROOT.")
    ap.add_argument("root", nargs="?", default=ROOT, help="the project's folder, this one by default")
    print(json.dumps(facts(os.path.abspath(ap.parse_args().root)), indent=1))
