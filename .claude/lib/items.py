#!/usr/bin/env python3
"""items.py — the item numbers a turn names. "items 15 to 21" is seven."""

import re

# "item 55", "items 61 and 62", "items 15 to 21".
NAMED = re.compile(r"\bitems?\s+(\d+(?:\s*(?:,\s*|\s+and\s+|\s+to\s+|–|-)\s*\d+)*)", re.I)


def numbers(group: str) -> list:
    """The item numbers one named group holds, in order. "1 to 4" is four."""
    out, last, span = [], None, False
    for tok in re.findall(r"\d+|to|–|-", group):
        if not tok.isdigit():
            span = True
            continue
        n = int(tok)
        out += range(last + 1, n + 1) if span and last is not None else [n]
        last, span = n, False
    return out


def asked(text: str) -> list:
    """Every item number a text names, once each, in order."""
    return sorted({n for m in NAMED.finditer(text) for n in numbers(m.group(1))})


# An item's heading line: "55 · its title", "## 55 · …", "**55 · …**",
# "- **55 · …**", "Item 55 · …", "> 55 · …". Every reader of one reads here.
HEADING = re.compile(r"^[\s>*#-]*(?:item\s+)?(\d+)\s*·", re.I | re.M)


# Words in quotes are quoted, never named: "item 6" talks about the words.
# sentences.py reads it from here: it imports this module, never the reverse.
QUOTE = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”")
