"""yes.py — my yes, read with the Ruling it answers, so every tool waiting on my words takes it."""

import os
import re
import time

import registry
import transcripts

# My yes, however I type it: "yes", "agreed", "confirmed. proceed", "go ahead", "do it".
YES = re.compile(r"^\s*(?:yes|yeah|yep|yup|agreed?|ok(?:ay)?|confirm(?:ed)?|proceed|go(?: ahead| on)?|do it"
                 r"|build it|perfect|sure|approved?|sounds good)\b", re.I)
# A reply saying no, not or don't, which is never my yes, whatever opens it.
NO = re.compile(r"\b(?:no|not|don'?t|do not|never)\b", re.I)
# A file my message names for its reader to act on.
NAMED = re.compile(r"[\w./-]+\.(?:md|txt)\b")


def ruling(text: str) -> str:
    """The words after TEXT's last "Ruling:", or ""."""
    return next((ln.split("Ruling:", 1)[1].strip() for ln in reversed(text.splitlines()) if "Ruling:" in ln), "")


def agrees(words: str, asked: str) -> bool:
    """Whether WORDS say yes to the Ruling ASKED: a yes word, or ASKED's own verb opening them, and no no."""
    verb = re.match(r"(?:I\s+)?(\w+)", asked)
    first = re.match(r"\s*(\w+)", words)
    opens = bool(verb and first and first[1].lower() == verb[1].lower())
    return bool(asked) and (bool(YES.match(words)) or opens) and not NO.search(words)


def meant(words: str, before: str) -> str:
    """WORDS, and when they say yes, the Ruling of BEFORE they answer, on a line of its own."""
    asked = ruling(before)
    return f"{words}\n{asked}" if agrees(words, asked) else words


def each(records) -> list:
    """Each of my messages among RECORDS, oldest first, as (its record, meant())."""
    # A yes answers only the turn just before it: my message clears what came earlier.
    out, before = [], ""
    for d in records:
        if d.get("type") == "assistant":
            before = transcripts.texts(d.get("message") or {}).strip() or before
        elif d.get("type") in ("user", "attachment") and (w := transcripts.mine(d)):
            out.append((d, meant(w, before)))
            before = ""
    return out


def said(records) -> list:
    """Each of my messages among RECORDS, oldest first, as meant()."""
    return [w for _, w in each(records)]


def handed(words: str, at: str) -> list:
    """The text of each file of this project WORDS name, as I sent it at AT."""
    # One written again since is no longer what I sent: it asks nothing as me.
    out = []
    for name in dict.fromkeys(NAMED.findall(words)):
        path = os.path.realpath(os.path.join(registry.ROOT, name))
        if not path.startswith(os.path.realpath(registry.ROOT) + os.sep):
            continue
        try:
            if at and time.strftime(transcripts.STAMP, time.localtime(os.path.getmtime(path))) <= at:
                with open(path) as f:
                    out.append(f.read())
        except (OSError, ValueError):
            continue
    return out


def latest(path: str) -> tuple | None:
    """My latest message in transcript PATH, as (its stamp, meant()); ("", "") when none; None when unread."""
    # The tail is read first, the whole file only when it holds none of mine.
    if not (path and os.path.isfile(path)):
        return None
    try:
        for got in (registry.tail(path), transcripts.records(path)):
            if found := each(got):
                return transcripts.stamp(found[-1][0]), found[-1][1]
    except OSError:
        return None
    return "", ""
