#!/usr/bin/env python3
"""line.py — joins this Mac's line for a test file, a lint, a type check or a hidden-browser walk started directly."""

import os
import re
import sys

ROOT = re.sub(r"-fix-\d+$", "", os.path.realpath(__file__).split("/.claude/")[0])
LIMIT = os.path.join(ROOT, "code", "host", "test-limit.ts")
# The project's saved code, or a fix copy's: what it opens takes its own turn.
MINE = re.compile(re.escape(ROOT) + r"(-fix-\d+)?/(?!\.claude/state/)")
TOOL_TEST = re.compile("(" + re.escape(ROOT) + r"(?:-fix-\d+)?/\.claude/)(?:tools|hooks)/[^/]+-test\.py")
# An option whose next word is its value, and one whose next word is the program itself.
TAKES = {"-X", "-W", "-r", "--require", "--import", "--loader", "-C", "--conditions"}
INLINE = {"-c", "-e", "-p", "--eval", "--print"}
# A script opening a hidden browser loads one of these by name, starts it by npx, or names it and launches something:
# a walk may load it by a path it builds. One only naming it, as a log's reader does, opens none.
BROWSER = re.compile(r"""^\s*(?:from|import)\s+(?:playwright|puppeteer)\b"""
                     r"""|\b(?:require|import|import_module)\s*\(\s*["'`][^"'`\n]*(?:playwright|puppeteer)"""
                     r"""|\bfrom\s*["'][^"'\n]*(?:playwright|puppeteer)"""
                     r"""|\bnpx\b[^\n]*(?:playwright|puppeteer)"""
                     r"""|\A(?=[\s\S]*(?:playwright|puppeteer|chromium))(?=[\s\S]*\.(?:launch\w*|connectOverCDP)\s*\()""", re.I | re.M)


def main_of(args: list) -> tuple:
    """The file a program runs, or "", the words after it, and the program text typed in its place."""
    i = 0
    while i < len(args) and args[i].startswith("-") and args[i] != "-":
        if args[i] in INLINE:
            return "", args[i + 2:], "".join(args[i + 1:i + 2])
        if args[i] == "-m":
            return "", [], ""
        i += 2 if args[i] in TAKES else 1
    return (os.path.realpath(args[i]) if args[i:] and args[i] != "-" else ""), args[i + 1:], ""


def door(file: str, rest: list, args: list) -> list:
    """What test-limit.ts is told of a node test or check, or []."""
    if file.endswith(("/test-limit.ts", "/src/run/test.ts")):
        return []
    if "--test" in args[:len(args) - len(rest)]:
        return ["kept"]
    if re.search(r"/(tsc|tsc\.js)$", file) and any(w.lower() == "--noemit" for w in rest):
        return ["check", "typecheck"]
    if os.path.basename(file) == "biome" and next((w for w in rest if not w.startswith("-")), "") in ("check", "lint", "ci") \
            and not any(w.startswith(("--write", "--fix", "--apply")) for w in rest):
        return ["check", "lint"]
    return ["check", "static"] if file.endswith("/static-check.ts") else []


def joined(program: str, args: list, piped: str) -> list:
    """The command that runs PROGRAM in its turn, or PROGRAM itself when it is light."""
    file, rest, text = main_of(args)
    if os.path.basename(program) == "node":
        if (os.getcwd() + "/").startswith(ROOT + "/") and (kind := door(file, rest, args)):
            return [program, LIMIT, *kind, "node", *args]
    elif found := TOOL_TEST.fullmatch(file):
        return [program, found.group(1) + "tools/tool-tests.py", "run", file]
    if file and not MINE.match(file):
        with open(file, errors="ignore") as f:
            text = f.read(1_000_000)
    if BROWSER.search(text or piped):
        return [sys.executable, os.path.join(ROOT, ".claude", "tools", "capped.py"), program, *args]
    return [program, *args]


if __name__ == "__main__":
    typed, real, *given = sys.argv[1:]
    words, said = [real, *given], ""
    try:
        if typed:
            with open(typed, errors="ignore") as source:
                said = source.read()
            os.unlink(typed)
        words = joined(real, given, said)
    except OSError:
        pass  # a file it cannot read is the real program's to name
    if words != [real, *given]:
        os.environ["LINE_JOINED"] = "1"
    os.execv(words[0], words)
