#!/usr/bin/env python3
"""words-added.py — a session told how many words its edit added to a document or a code comment, with three questions."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import project  # noqa: E402

# The vault, and the docs folder .claude/project.json names, when it names one.
PATTERN = (rf"^{re.escape(hook.ROOT)}/(knowledge/" + (f"|{re.escape(project.DOCS)}" if project.DOCS else "")
           + r").+\.md$")
# A code file, outside the folders no session writes by hand.
CODE = (rf"^{re.escape(hook.ROOT)}/(?!(?:.*/)?(?:node_modules|state|generated|dist)/)"
        r".+\.(?:py|tsx?|jsx?|css|sh)$")
# A line opening a comment, after its indent; never a script's #! line.
COMMENT = re.compile(r"^\s*(?:#(?!!)|//|/\*|\*)")
TRIPLE = re.compile(r'"""|\'\'\'')

QUESTIONS = ("Does a comment say what the code shows? Does a line retell what another file says? "
             "Does an example exist that nobody misread?")


def added(event: dict) -> int:
    """Words the edit added, less those it removed; a new file counts whole."""
    response = event.get("tool_response") or {}
    if response.get("type") == "create":
        return len((response.get("content") or "").split())
    count = 0
    for hunk in response.get("structuredPatch") or []:
        for line in hunk.get("lines") or []:
            if line and line[0] in "+-":
                count += len(line[1:].split()) * (1 if line[0] == "+" else -1)
    return count


def comments(lines: list) -> int:
    """Comment words among LINES, each (sign, text); a 0 sign only moves the quote state."""
    count, quoted = 0, False
    for sign, text in lines:
        quotes = len(TRIPLE.findall(text))
        if sign and (quoted or quotes or COMMENT.match(text)):
            count += sign * len(text.split())
        quoted ^= quotes % 2 == 1
    return count


def commented(event: dict) -> int:
    """Comment words the edit added, less those it removed."""
    response = event.get("tool_response") or {}
    if response.get("type") == "create":
        return comments([(1, x) for x in (response.get("content") or "").split("\n")])
    count = 0
    for hunk in response.get("structuredPatch") or []:
        lines = [x for x in hunk.get("lines") or [] if x]
        # Old and new lines are read apart, each in order, for its own quote state.
        count += comments([(1 if x[0] == "+" else 0, x[1:]) for x in lines if x[0] != "-"])
        count += comments([(-1 if x[0] == "-" else 0, x[1:]) for x in lines if x[0] != "+"])
    return count


def main() -> None:
    found, event = hook.written(f"{PATTERN}|{CODE}")
    code = not found.group(0).endswith(".md")
    n = commented(event) if code else added(event)
    if n <= 0:
        sys.exit(0)
    rel = found.group(0)[len(hook.ROOT) + 1:]
    said = (f"This edit added {n} comment words to `{rel}`. A code comment is a document." if code else
            f"This edit added {n} words to `{rel}`. A line added to a document is something new.")
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse", "additionalContext": f"{said} {QUESTIONS}"}}))


if __name__ == "__main__":
    main()
