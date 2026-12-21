#!/usr/bin/env python3
"""code-writes.py — refuses a shell command that writes a code file where other sessions write too."""

# In the shared project two sessions would erase each other's lines: Write and Edit refuse a file not read first.
# Nobody else writes in a session's own fix copy, its state or a scratch folder, so a shell write passes there.

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import registry  # noqa: E402

CODE = ("js", "mjs", "cjs", "ts", "tsx", "jsx", "py", "css", "sql", "sh", "swift")
PATH = r"""[^\s'"`;|&<>()]+\.(?:""" + "|".join(CODE) + r")\b"
QUOTED = r"""["']([^"'\n]+\.(?:""" + "|".join(CODE) + r"))[\"']"

# The quoted words before the files are sed's own expressions: a path one names is not written.
INPLACE = re.compile(r"\b(?:sed|perl)\s+(?:-\w*\s+)*-\w*i\w*\b"
                     rf"""(?:\s*(?:-e\s+)?(?:'(?!{PATH}')[^'\n]*'|"(?!{PATH}")(?:\\.|[^"\\\n])*"))*+[^\n;|&]*?({PATH})""")
REDIRECT = re.compile(r"(?<![<\d&=-])(?:>>?|\btee(?:\s+-a)?)\s*[\"']?(" + PATH + ")")
SETS = re.compile(r"\b(\w+)\s*=\s*(?:Path\()?" + QUOTED)
# A name set to any quoted path, a code file's or another's.
SET_ANY = re.compile(r"""\b(\w+)\s*=\s*(?:Path\()?["'][^"'\n]+["']""")
OPENS = re.compile(
    r"""\bopen\(\s*(?:(\w+)|""" + QUOTED + r""")\s*,\s*(?:mode\s*=\s*)?["'][^"']*[wax+]""")
METHOD = re.compile(r"""(?:(\w+)|Path\(\s*""" + QUOTED + r"""\s*\))\.write_(?:text|bytes)\(""")
NODE = re.compile(r"""\bwriteFile(?:Sync)?\(\s*(?:(\w+)|""" + QUOTED + ")")
CD = re.compile(r"""(?:(?:^|[;&|\n(]\s*)cd\s+|\bos\.chdir\()["']?([^\s'";&|)]+)""")
# A shell name set to a folder: S=/tmp/walk, or a fresh scratch one, S=$(mktemp -d).
NAMES = re.compile(r"""(?:^|[;&|\n]\s*|\bexport\s+)(\w+)=["']?(?:([^\s'";&|$()]+)|\$\(mktemp\b)""")

# What a cat writes into a file: its heredoc.
FED = re.compile(r"""(\bcat\s*>[^\n]*<<-?\s*['"]?(\w+)['"]?[^\n]*\n).*?^\s*\2$""", re.S | re.M)

REFUSAL = ("Refused: in the shared project, code is written with Edit or Write, never by the shell: {file}. "
           "Read it, then Edit it. Your own fix copy and a scratch folder take a shell write, "
           "knowledge/0010-playbook/0015-coding/the-coding-axioms.md, axiom 1.")


def project() -> str:
    """This project's folder, as the call names it."""
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    return re.sub(r"-fix-\d+$", "", os.path.realpath(root))


def shared(path: str, here: str, number: str) -> bool:
    """Whether PATH, read from HERE, sits in the shared project, or in another session's fix copy than NUMBER's."""
    full = os.path.realpath(os.path.join(here, os.path.expanduser(path)))
    at = re.match(re.escape(project()) + r"(?:-fix-(\d+))?(?=/|$)", full)
    return bool(at) and not (at.group(1) and at.group(1) == number) and not full[at.end():].startswith("/.claude/state/")


def targets(command: str) -> list:
    """Each code path COMMAND's text writes, as (path, where in the text)."""
    # A write through a name the text never sets, as a loop over a table of files, writes every code path it quotes.
    named = {m.group(1): m.group(2) for m in SETS.finditer(command)}
    elsewhere = set(SET_ANY.findall(command)) - set(named)
    found = [(m.group(1), m.start()) for pattern in (INPLACE, REDIRECT) for m in pattern.finditer(command)]
    for pattern in (OPENS, METHOD, NODE):
        for m in pattern.finditer(command):
            name = m.group(1) or ""
            if m.group(2) or name in named:
                found.append((m.group(2) or named[name], m.start()))
            elif name not in elsewhere:
                found += [(q, m.start()) for q in re.findall(QUOTED, command)]
    return found


def written(command: str, cwd: str, number: str) -> str:
    """The first code file COMMAND writes where other sessions write too, or ""."""
    names = {**os.environ, **{m.group(1): m.group(2) or "/tmp/scratch" for m in NAMES.finditer(command)}}
    command = re.sub(r"\$(?:\{(\w+)\}|(\w+))", lambda m: names.get(m.group(1) or m.group(2), m.group(0)), command)
    # A script written to scratch runs nothing yet: its own words write no file.
    command = re.sub(FED, r"\1", command)
    folders = [(0, cwd)]
    for m in CD.finditer(command):
        folders.append((m.start(), os.path.join(folders[-1][1], os.path.expanduser(m.group(1)))))
    return next((f for f, at in targets(command)
                 if shared(f, [folder for start, folder in folders if start <= at][-1], number)), "")


def main() -> None:
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return
    said = (event.get("tool_input") or {}) if isinstance(event, dict) else {}
    if not isinstance(said, dict) or not isinstance(said.get("command"), str):
        return
    file = written(said["command"], event.get("cwd") or os.getcwd(), registry.number_of(event.get("session_id") or "") or "")
    if file:
        hook.answering = "PreToolUse"
        hook.done(REFUSAL.format(file=file))


if __name__ == "__main__":
    main()
