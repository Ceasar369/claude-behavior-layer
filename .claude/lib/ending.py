"""ending.py — the words that may end another session, and the rest refused.

In words for another session, only /9-session-stop and /reaper end it. Its
reader takes any other stopping word as mine, and ends itself: its folder
goes, with every document inside. On 27 November session 99's side note
told session 98 "Then stop", meaning no further wave. Session 98 ended,
and its document went. Holding off is said one way: "Stay idle."

refused(words) names each stopping word found, as written. The two
commands pass, and so does code inside backticks, which names and asks
nothing. Exit passes as a process's status: "exit 0", "exit code". Close
and end pass said of anything but the session or its turn: "close wave 2",
"its end state".
"""

import re

# The two commands that end a session, taken out before the words are read.
COMMANDS = re.compile(r"/?9-session-stop(?: now)?|/reaper\b[\d ,]*", re.I)
# Code inside backticks: a file, a command, a name.
CODE = re.compile(r"`[^`\n]*`")
# A stopping word, whatever it is said of.
ALWAYS = re.compile(
    r"\b(?:stop(?:s|ped|ping)?|halt(?:s|ed|ing)?|paus(?:e|es|ed|ing)|quit(?:s|ting)?"
    r"|ceas(?:e|es|ed|ing)|kill(?:s|ed|ing)?|shut(?:s|ting)? down|terminat(?:e|es|ed|ing))\b", re.I)
# Exit, unless it is a process's exit status.
EXIT = re.compile(r"\bexit(?:s|ed|ing)?\b(?!\s+(?:\d|code|status))", re.I)
CLOSE_END = r"(?:clos(?:e|es|ed|ing)|end(?:s|ed|ing)?)"
# Close or end said of the session or its turn, or alone as an order.
OF_SESSION = re.compile(
    rf"\b{CLOSE_END}\s+(?:yourself|itself|(?:your|this|the) (?:session|pane|turn)|sessions? \d+)\b"
    rf"|(?:^|[.!?:]\s+|\b(?:then|and)\s+){CLOSE_END}\s*[.!]", re.I | re.M)


def refused(words: str) -> list:
    """Each stopping word in `words` that may read as ending its reader, as
    written, once each, in order."""
    plain = CODE.sub(" ", COMMANDS.sub(" ", words))
    found = sorted((m.start(), m.group(0).strip(" .!")) for pattern in (ALWAYS, EXIT, OF_SESSION)
                   for m in pattern.finditer(plain))
    return list(dict.fromkeys(word for _, word in found))


def refusal(found: list) -> str:
    """Why words for another session are refused, and what to write instead."""
    said = ", ".join(f'"{w}"' for w in found)
    return (f"Refused: {said} may read as ending its reader. Only `/9-session-stop` and `/reaper` "
            "end a session. To hold it off, write \"Stay idle.\" Name anything else that ends for "
            "itself: a wave, a wait, a drive.")
