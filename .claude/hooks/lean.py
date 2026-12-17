#!/usr/bin/env python3
"""lean.py — refuses an edit leaving read-first words past their ceiling, a long opening, or a dated comment."""

import argparse
import ast
import fnmatch
import io
import json
import os
import re
import subprocess
import sys
import tokenize

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402

# A ceiling of None checks nothing: the sweep sets each number as its cuts land.
SHARED = (("CLAUDE.md", ".claude/rules/talking.md", ".claude/rules/thinking.md", "knowledge/MOC.md"), 6000)
SKILL = (".claude/skills/*/SKILL.md", 2000)

CODE = re.compile(r"^(?!(?:.*/)?(?:node_modules|state|generated|dist)/).+\.(py|tsx?|jsx?|mjs)$")
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
DATED = re.compile(rf"\b(?:\d{{1,2}} (?:{MONTHS})|(?:{MONTHS}) \d{{1,2}})\b|\b20\d\d-\d\d-\d\d\b"
                   r"|\b[Ss]ession \d{2}\b")
DATED_SAID = "a comment names a date or session; git holds history"


def words(base: str, rel: str, text: dict) -> int:
    """REL's word count, from TEXT when it holds the file's coming content."""
    if rel in text:
        return len(text[rel].split())
    try:
        with open(os.path.join(base, rel), encoding="utf-8") as f:
            return len(f.read().split())
    except OSError:
        return 0


def ceilings(base: str, text: dict) -> list:
    """Each ceiling the files in TEXT would pass."""
    found = []
    group, ceiling = SHARED
    if ceiling and any(rel in group for rel in text):
        total = sum(words(base, rel, text) for rel in group)
        if total > ceiling:
            found.append(f"CLAUDE.md, both rules and the vault index hold {total} words, past their "
                         f"ceiling of {ceiling}: cut {total - ceiling} first")
    pattern, ceiling = SKILL
    for rel in text:
        if ceiling and fnmatch.fnmatch(rel, pattern):
            total = words(base, rel, text)
            if total > ceiling:
                found.append(f"{rel} holds {total} words, past its ceiling of {ceiling}: cut {total - ceiling} first")
    return found


def python(text: str) -> list:
    """Python's long docstrings and dated comments, each as (line, reason)."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    found = []
    for node in [tree] + [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]:
        said = ast.get_docstring(node, clean=False)
        if not said:
            continue
        at = node.body[0].lineno
        lines = len(said.strip().splitlines())
        if lines > 1:
            found.append((at, f"the opening runs {lines} lines; one line says the job" if node is tree else
                          f"`{node.name}`'s docstring runs {lines} lines; one line, or none"))
        if DATED.search(said):
            found.append((at, DATED_SAID))
    try:
        for token in tokenize.generate_tokens(io.StringIO(text).readline):
            if token.type == tokenize.COMMENT and DATED.search(token.string):
                found.append((token.start[0], DATED_SAID))
    except (tokenize.TokenError, IndentationError):
        pass
    return found


def script(text: str) -> list:
    """TypeScript's and JavaScript's long openings, long doc blocks and dated comments."""
    found = []
    lines = text.split("\n")
    start = 1 if lines and lines[0].startswith("#!") else 0
    opening, inside = 0, False
    for line in lines[start:]:
        bare = line.strip()
        if inside or bare.startswith(("//", "/*")):
            inside = (inside or bare.startswith("/*")) and not bare.endswith("*/")
            opening += bool(bare.strip("/*").strip())
        else:
            break
    if opening > 1:
        found.append((start + 1, f"the opening runs {opening} lines; one line says the job"))
    for block in re.finditer(r"/\*\*[\s\S]*?\*/", text):
        said = [x for x in (y.strip().strip("/*").strip() for y in block.group(0).split("\n")) if x]
        at = text.count("\n", 0, block.start()) + 1
        if len(said) > 1 and at > start + 1:
            found.append((at, f"a doc block runs {len(said)} lines; one line, or none"))
    # The lookbehind keeps an address's // out: "https://x.y" holds no comment.
    for comment in re.finditer(r"(?<![:\w\"'`/])//[^\n]*|/\*[\s\S]*?\*/", text):
        if DATED.search(comment.group(0)):
            found.append((text.count("\n", 0, comment.start()) + 1, DATED_SAID))
    return found


def breaches(base: str, text: dict) -> list:
    """Every breach the files in TEXT would hold, as readable lines."""
    found = ceilings(base, text)
    for rel, content in sorted(text.items()):
        kind = CODE.match(rel)
        if kind:
            for at, why in (python if kind.group(1) == "py" else script)(content):
                found.append(f"{rel}, line {at}: {why}")
    return found


def coming(event: dict) -> tuple:
    """The edited file's root, its path there, and its content once the edit lands."""
    call = event.get("tool_input") or {}
    path = os.path.realpath(os.path.join(str(event.get("cwd") or hook.ROOT), call.get("file_path") or ""))
    root = os.path.realpath(hook.ROOT)
    copy = re.match(re.escape(root) + r"-fix-\d+(?=" + re.escape(os.sep) + ")", path)
    base = copy.group(0) if copy else root
    rel = os.path.relpath(path, base)
    if rel.startswith(os.pardir):
        return None
    if event.get("tool_name") == "Write":
        return base, rel, call.get("content") or ""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return None
    old, new = call.get("old_string") or "", call.get("new_string") or ""
    return base, rel, (text.replace(old, new) if call.get("replace_all") else text.replace(old, new, 1))


def main() -> None:
    ap = argparse.ArgumentParser(description="With no verb, a PreToolUse hook on Edit and Write.")
    ap.add_argument("verb", nargs="?", choices=["check"], help="check: every breach in PATHS, or in every tracked file")
    ap.add_argument("paths", nargs="*")
    args = ap.parse_args()
    if args.verb == "check":
        paths = args.paths or subprocess.run(["git", "ls-files"], cwd=hook.ROOT, capture_output=True,
                                             text=True).stdout.split()
        text = {}
        for rel in paths:
            if CODE.match(rel) or rel in SHARED[0] or fnmatch.fnmatch(rel, SKILL[0]):
                try:
                    with open(os.path.join(hook.ROOT, rel), encoding="utf-8") as f:
                        text[rel] = f.read()
                except (OSError, UnicodeDecodeError):
                    pass
        found = breaches(hook.ROOT, text)
        print("\n".join(found) or "No breach.")
        sys.exit(1 if found else 0)
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return
    if not isinstance(event, dict) or event.get("tool_name") not in ("Edit", "Write"):
        return
    edit = coming(event)
    if not edit:
        return
    base, rel, content = edit
    found = breaches(base, {rel: content})
    if found:
        hook.answering = "PreToolUse"
        hook.done("Refused: " + "; ".join(found[:3]) + (f"; and {len(found) - 3} more" if len(found) > 3 else "")
                  + ". Coding axiom 5 and thinking.md's ceiling rule it. Fix those lines in your edit, then edit again.")


if __name__ == "__main__":
    main()
