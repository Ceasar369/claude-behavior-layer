"""prompt_box.py — what sits in a Claude Code prompt, read off its pane's screen: my unsent words, or its suggestion."""

import re

import iterm

# A rule across the pane: above its prompt, beneath it, and above a dialog.
RULE = re.compile(r"^\s*─{8,}")
# The prompt's own mark: "❯", or "!" once it takes a shell command.
MARKS = ("❯", "!")


def text_of(runs: list) -> str:
    return "".join(r[0] for r in runs).rstrip()


def box(lines: list) -> tuple:
    """The prompt between its two rules, as (its faint text, the words typed); None for both when it is not drawn."""
    texts = [text_of(runs) for runs in lines]
    at = next((i for i in range(len(texts) - 1, 0, -1)
               if texts[i].lstrip().startswith(MARKS) and RULE.match(texts[i - 1])), 0)
    if not at:
        return None, None
    faint, typed = [], []
    for i in range(at, len(lines)):
        if i > at and RULE.match(texts[i]):
            break
        faint.append("".join(t for t, _, dim in lines[i] if dim))
        typed.append("".join(t for t, _, dim in lines[i] if not dim))
    # An empty shell prompt keeps its "!": a line typed there would run as a command.
    return " ".join(" ".join(faint).split()), " ".join(" ".join(typed).replace("❯", "", 1).split())


def hint(lines: list) -> str:
    """The reply Claude Code suggests: faint text alone on its prompt."""
    faint, typed = box(lines)
    return "" if typed else faint or ""


def unsent(pane: str) -> str | None:
    """My words sitting unsent in a pane's prompt, "" when none, None when the pane does not draw its prompt."""
    # A pane of a few lines draws no prompt.
    return box(iterm.screen(pane))[1]
