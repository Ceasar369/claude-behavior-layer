#!/usr/bin/env python3
"""fix.py — which files are my layer, and where a session's copy of it sits."""
# My layer is what every running session uses at its next call: .claude/ but each session's own work and git's
# worktrees, CLAUDE.md, and the playbook. Tools and hooks both read it here, so they never disagree.
# digest() is a file's content as a copy's base and a landing keep it.

import hashlib
import os

# The layer, from the project's root.
LAYER = (".claude", "CLAUDE.md", os.path.join("knowledge", "0010-playbook"))
# What of .claude/ is no layer: each session's own work, and git's worktrees.
STAYS = (os.path.join(".claude", "state"), os.path.join(".claude", "worktrees"))
# Files no copy needs: Python's and the Finder's own.
NOISE = ("__pycache__", ".DS_Store")
# Each copied file's digest as a copy was made, in the copy's root. A folder holding it is a copy.
BASE = "fix-base.json"


def home(root: str, nn: str) -> str:
    """Where session NN's copy of the project at ROOT sits: beside it, outside it."""
    return os.path.join(os.path.dirname(root), f"{os.path.basename(root)}-fix-{nn}")


def layer(rel: str) -> bool:
    """Whether REL, a path from the project's root, is a layer file."""
    rel = os.path.normpath(rel)
    inside = any(rel == part or rel.startswith(part + os.sep) for part in LAYER)
    return inside and not any(rel == part or rel.startswith(part + os.sep) for part in STAYS)


def digest(path: str) -> str:
    """One file's content, as its SHA-256. A link is its target's name."""
    if os.path.islink(path):
        return "link:" + os.readlink(path)
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def files(root: str) -> list:
    """Every layer file under ROOT, as its path from there, sorted."""
    out = []
    for part in LAYER:
        top = os.path.join(root, part)
        if os.path.isfile(top):
            out.append(part)
        for base, dirs, names in os.walk(top):
            rel = os.path.relpath(base, root)
            dirs[:] = [d for d in dirs if d not in NOISE and os.path.join(rel, d) not in STAYS]
            out += [os.path.join(rel, n) for n in names if n not in NOISE]
    return sorted(out)
