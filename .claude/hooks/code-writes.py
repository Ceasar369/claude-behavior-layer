#!/usr/bin/env python3
"""code-writes.py — refuses a shell command that writes a code file, in every session."""

# Code is written with Write and Edit, the coding axioms' first: they refuse a file not read first,
# and the hooks after them lint it and count its words. The shell only copies, moves and deletes.
# A session keeps its own scratch under .claude/state/, so a write there passes.

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402

CODE = ("js", "mjs", "cjs", "ts", "tsx", "jsx", "py", "css", "sql", "sh", "swift")
PATH = r"""[^\s'"`;|&<>()]+\.(?:""" + "|".join(CODE) + r")\b"
QUOTED = r"""["']([^"'\n]+\.(?:""" + "|".join(CODE) + r"))[\"']"

INPLACE = re.compile(r"\b(?:sed|perl)\s+(?:-\w*\s+)*-\w*i\w*\b[^\n;|&]*?(" + PATH + ")")
REDIRECT = re.compile(r"(?<![<\d&=-])(?:>>?|\btee(?:\s+-a)?)\s*[\"']?(" + PATH + ")")
SETS = re.compile(r"\b(\w+)\s*=\s*(?:Path\()?" + QUOTED)
# A name set to any quoted path, a code file's or another's.
SET_ANY = re.compile(r"""\b(\w+)\s*=\s*(?:Path\()?["'][^"'\n]+["']""")
OPENS = re.compile(
    r"""\bopen\(\s*(?:(\w+)|""" + QUOTED + r""")\s*,\s*(?:mode\s*=\s*)?["'][^"']*[wax+]""")
METHOD = re.compile(r"""(?:(\w+)|Path\(\s*""" + QUOTED + r"""\s*\))\.write_(?:text|bytes)\(""")
NODE = re.compile(r"""\bwriteFile(?:Sync)?\(\s*(?:(\w+)|""" + QUOTED + ")")
CD = re.compile(r"""(?:^|[;&|\n]\s*)cd\s+["']?([^\s'";&|]+)""")

REFUSAL = ("Refused: code is written with Edit or Write, never by the shell: {file}. "
           "Read it, then Edit it. The shell only copies, moves and deletes, "
           "knowledge/0010-playbook/0015-coding/the-coding-axioms.md, axiom 1.")


def project() -> str:
    """This project's folder, as the call names it."""
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    return re.sub(r"-fix-\d+$", "", os.path.realpath(root))


def inside(path: str, here: str) -> bool:
    """Whether PATH, read from HERE, sits in this project or one of its fix copies."""
    full = os.path.realpath(os.path.join(here, os.path.expanduser(path)))
    at = re.match(re.escape(project()) + r"(?:-fix-\d+)?(?=/|$)", full)
    return bool(at) and not full[at.end():].startswith("/.claude/state/")


def targets(command: str) -> list:
    """Each code path COMMAND's text writes."""
    # A write through a name the text never sets, as a loop over a table of files, writes every code path it quotes.
    named = {m.group(1): m.group(2) for m in SETS.finditer(command)}
    elsewhere = set(SET_ANY.findall(command)) - set(named)
    quoted = re.findall(QUOTED, command)
    found = [m.group(1) for m in INPLACE.finditer(command)]
    found += [m.group(1) for m in REDIRECT.finditer(command)]
    for pattern in (OPENS, METHOD, NODE):
        for m in pattern.finditer(command):
            name = m.group(1) or ""
            if m.group(2) or name in named:
                found.append(m.group(2) or named[name])
            elif name not in elsewhere:
                found += quoted
    return [f for f in found if f]


def written(command: str, cwd: str) -> str:
    """The first code file in this project COMMAND writes, or ""."""
    cd = CD.search(command)
    here = os.path.join(cwd, os.path.expanduser(cd.group(1))) if cd else cwd
    return next((f for f in targets(command) if inside(f, here)), "")


def main() -> None:
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return
    said = (event.get("tool_input") or {}) if isinstance(event, dict) else {}
    if not isinstance(said, dict) or not isinstance(said.get("command"), str):
        return
    file = written(said["command"], event.get("cwd") or os.getcwd())
    if file:
        hook.answering = "PreToolUse"
        hook.done(REFUSAL.format(file=file))


if __name__ == "__main__":
    main()
