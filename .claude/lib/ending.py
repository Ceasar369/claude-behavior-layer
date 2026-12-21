"""ending.py — the words that may end another session, and the rest refused."""
# In words for another session, only /9-stop ends it. Its reader takes any other stopping word as mine
# and ends itself: its folder goes, with every document inside. Holding off is said one way: "Stay idle."
# The command passes, and so does code inside backticks, which names and asks nothing.
# Exit passes as a process's status ("exit 0", "exit code"). Every other stopping word passes said of
# anything but its reader, its session, its pane or its turn: "close wave 2", "pause the drive",
# "follow.py stops demanding". Said of those, or alone as an order ("Stop.", "then pause."), it is refused.

import re

# The command that ends a session, taken out before the words are read.
COMMANDS = re.compile(r"/?9-stop(?: now|[\d ,]*)", re.I)
# Code inside backticks: a file, a command, a name.
CODE = re.compile(r"`[^`\n]*`")
# A stopping word, refused only by the patterns below.
STOPPING = (r"(?:stop(?:s|ped|ping)?|halt(?:s|ed|ing)?|paus(?:e|es|ed|ing)|quit(?:s|ting)?"
            r"|ceas(?:e|es|ed|ing)|kill(?:s|ed|ing)?|shut(?:s|ting)? down|terminat(?:e|es|ed|ing))")
# What the reader is: itself, its session, its pane, its turn.
READER = r"(?:yourself|itself|(?:your|this|the) (?:session|pane|turn)|sessions? \d+)"
# Where an order starts: the line, a sentence, or "then" and "and".
ORDER = r"(?:^|(?<=[.!?:;])\s+|\b(?:then|and)\s+)"
# Exit, unless it is a process's exit status.
EXIT = re.compile(r"\bexit(?:s|ed|ing)?\b(?!\s+(?:\d|code|status))", re.I)
CLOSE_END = r"(?:clos(?:e|es|ed|ing)|end(?:s|ed|ing)?)"
# Close or end said of the reader, or alone as an order.
OF_SESSION = re.compile(
    rf"\b{CLOSE_END}\s+{READER}\b"
    rf"|(?:^|[.!?:]\s+|\b(?:then|and)\s+){CLOSE_END}\s*[.!]", re.I | re.M)
# Any other stopping word said of the reader, or alone as an order: "Stop.", "then pause, and",
# "Halt and ask me.", "Quit now.". Only the word itself is named.
OF_READER = re.compile(
    rf"\b(?P<word>{STOPPING})\s+{READER}\b"
    rf"|{ORDER}(?P<alone>{STOPPING})(?:\s+(?:now|here|there|at once))?(?=\s*[.!,;]|\s*$|\s+and\b)",
    re.I | re.M)


def refused(words: str) -> list:
    """Each stopping word in `words` that may read as ending its reader, once each, in order."""
    plain = CODE.sub(" ", COMMANDS.sub(" ", words))
    found = sorted((m.start(), m.group(0).strip(" .!")) for pattern in (EXIT, OF_SESSION)
                   for m in pattern.finditer(plain))
    found += [(m.start(), m.group("word") or m.group("alone")) for m in OF_READER.finditer(plain)]
    found.sort()
    return list(dict.fromkeys(word for _, word in found))


def refusal(found: list) -> str:
    """Why words for another session are refused, and what to write instead."""
    said = ", ".join(f'"{w}"' for w in found)
    return (f"Refused: {said} may read as ending its reader. Only `/9-stop` "
            "ends a session. To hold it off, write \"Stay idle.\" Name anything else that ends for "
            "itself: a wave, a wait, a drive.")
