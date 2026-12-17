#!/usr/bin/env python3
"""items.py — the item numbers a turn names, and whether it lays each out."""
# One reading serves a body naming an item and a move asking one, so a range counts each item in it:
# "items 15 to 21" is seven, and passes only when all seven are laid out.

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


def laid_out(n: int, text: str) -> bool:
    """The text lays item n out, under its heading: "55 · its title"."""
    return any(int(m.group(1)) == n for m in HEADING.finditer(text))


# Words in quotes are quoted, never named: "item 6" talks about the words.
# sentences.py reads it from here: it imports this module, never the reverse.
QUOTE = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”")
# What opens an item's own words, right after its number: "item 55, Release …".
TITLED = (",", "·", ":", "(", "—", "–")


def bare(text: str, whole: str) -> list:
    """Each item TEXT names with no title, as "items 61 and 62", that WHOLE, the turn, never lays out."""
    out = []
    for line in text.split("\n"):
        line = QUOTE.sub("", line)
        for m in NAMED.finditer(line):
            if line[m.end():m.end() + 3].lstrip()[:1] in TITLED:
                continue
            nums = numbers(m.group(1))
            if not all(laid_out(n, whole) for n in nums):
                out.append(f"item{'s' if len(nums) > 1 else ''} {m.group(1)}")
    return list(dict.fromkeys(out))
