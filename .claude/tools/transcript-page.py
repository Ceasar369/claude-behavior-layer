#!/usr/bin/env python3
"""transcript-page.py — one session's whole transcript, as its Transcript tab draws it; imported, never run."""

# Dictation is the keyboard's own mic key: a home-screen web app cannot start it from a page's button.
# 1100 reads the pane's screen through iTerm only when the session's state moves, and never while its tab is hidden.

import base64
import hashlib
import json
import os
import pickle
import re
import sys
import threading
import time
from collections import Counter, OrderedDict
from itertools import groupby

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import ais  # noqa: E402
import awaited  # noqa: E402
import follow  # noqa: E402
import in_line  # noqa: E402
import iterm  # noqa: E402
import live  # noqa: E402
import models  # noqa: E402
import outside_talk  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import pictures  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import sent  # noqa: E402
import serve  # noqa: E402
import stall_alarm  # noqa: E402
import transcripts  # noqa: E402
import wake  # noqa: E402
import warm  # noqa: E402
from sentences import SEND_TO  # noqa: E402

esc = page.esc

# The slash menu, wave answers, advisor panel and status clock use their owners' rules.
skills_page = page.tool("skills-page")
clarify = page.tool("clarify-page")
advisor = page.tool("advisor-page")
draw = page.tool("statusline-draw")

# Each kind of tool call, said once and said many.
WORDS = {"command": ("command", "commands"), "read": ("read", "reads"), "search": ("search", "searches"),
         "fetch": ("page fetched", "pages fetched"), "browser": ("browser step", "browser steps"),
         "load": ("tool loaded", "tools loaded"), "agent": ("agent", "agents"), "other": ("other", "others")}

# What went in and what came back shows this much, then is cut.
SHOWN = 20_000

# An ended session's transcript, found by its title, and when. Finding it
# reads every transcript's title, seconds of work under 1100's lock, so only
# opening its page looks, once a minute at most: LATELY, in seconds.
ENDED: dict = {}
LATELY = 60


def located(nn: str, look: bool = False) -> str:
    """Session NN's transcript: its record's, an outside AI's as lib/outside_talk.py keeps it, else the newest one titled with its number."""
    rec = registry.entries().get(nn)
    if rec:
        return rec.get("transcript", "") or outside_talk.path(rec)
    at, path = ENDED.get(nn, (0.0, ""))
    if look and time.time() - at > LATELY:
        path = transcripts.find(nn)[0]
        ENDED[nn] = (time.time(), path)
    return path


def status(nn: str) -> str:
    """Claude Code's word for session NN, or an outside AI's own record's: busy, idle, shell or waiting."""
    sid = (registry.entries().get(nn) or {}).get("session_id")
    for _, records in registry.published() if sid else ():
        for f in records.values():
            d = registry.kept(f, registry.loaded) or {}
            if d.get("sessionId") == sid:
                return str(d.get("status", ""))
    return ""


# ---- a reply's words, as the turn's shape writes them ---------------------------

# The pane draws a reply through Claude Code's own markdown, and the card
# reads it the same way. A list keeps its numbers across the blank lines
# between its items, as 1. to 5. with a line under 1. stays 1. to 5. A list
# inside an item stays inside it, numbered a, b, c, as the pane numbers it.
# A quote, a rule, italics and struck words draw as they do there.
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
# A fence's info string naming a chart: ```mermaid.
CHART = re.compile(r"\s*mermaid\s*$", re.I)
HEAD = re.compile(r"^ {0,3}#{1,6}(?:[ \t]+|$)")
# A list item's marker: its indent, the marker, its number if it counts,
# then the space before its words.
LIST = re.compile(r"^( {0,3})([-*+]|(\d{1,9})[.)])( +|$)")
HR = re.compile(r"^ {0,3}([-*_])(?: *\1){2,} *$")
QUOTE = re.compile(r"^ {0,3}> ?")
# A paragraph's last line underlined, as "Title" over "---", makes it a heading.
UNDER = re.compile(r"^ {0,3}(?:=+|-+) *$")
INDENTED = re.compile(r"^ {4}")
START, END = "▼▼▼ START COPY ▼▼▼", "▲▲▲ END COPY ▲▲▲"
SENT_TO = re.compile(rf"^{SEND_TO}\.\Z", re.M)
# A hand-off written inside a paragraph, in one of talking.md's shapes: a
# command to type, here or in another session; my verdicts on a session's page;
# a file to paste elsewhere.
TYPED = re.compile(r"\btype `([^`\n]+)`(?: here| in session (\d{2}))?(?=[.,;:]|[ \t]*(?:\n|$))", re.I)
# A warning, never, not or don't, earlier in the same sentence: its command is no hand-off.
WARNED = re.compile(r"\b(?:never|not|don['’]t)\b[^.!?\n]*$", re.I)
VERDICTS = re.compile(r"\bsend my verdicts on session (\d{2})['’]s page\b", re.I)
FILED = re.compile(r"\bpaste `([^`\n]+)` into\b", re.I)
LABEL = re.compile(r"^\*\*([^*\n]+)\*\*$")
# A label that is an item's title: its number, then its answer.
ITEM = re.compile(r"\d+ · ")
# Your move's type, opening its first paragraph.
MOVE_TYPE = re.compile(r"(<div class=\"lab\">Your move</div><p>)(Ruling|Action|Answer|Wait)(?::| —)\s*")
# A table's second line: dashes between pipes, as |---|---|.
GRID = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
# Inside a line, first a code span, or a backslash keeping a mark as itself.
SPAN = re.compile(r"(`+)([\s\S]*?[^`])\1(?!`)|\\([!-/:-@\[-`{-~])")
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")
# A link opens only the web, a mail, or a page of 1100's own.
SAFE = re.compile(r"^(https?:|mailto:|/|#)")
# Then bold, italic and struck words, the widest mark first.
MARKS = [(re.compile(r"\*\*\*(?=\S)(.+?)(?<=\S)\*\*\*"), "<b><i>{}</i></b>"),
         (re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*"), "<b>{}</b>"),
         (re.compile(r"(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)"), "<b>{}</b>"),
         (re.compile(r"\*(?=[^\s*])(.+?)(?<=[^\s*])\*"), "<i>{}</i>"),
         (re.compile(r"(?<!\w)_(?=[^\s_])(.+?)(?<=[^\s_])_(?!\w)"), "<i>{}</i>"),
         (re.compile(r"~~(?=\S)(.+?)(?<=\S)~~"), "<del>{}</del>")]
HELD = re.compile("\x00(\\d+)\x00")


def inline(text: str) -> str:
    held = []

    def hold(html: str) -> str:
        held.append(html)
        return f"\x00{len(held) - 1}\x00"

    def span(m) -> str:
        if m.group(3):
            return hold(esc(m.group(3)))
        body = m.group(2).replace("\n", " ")
        return hold(f"<code>{esc(body[1:-1] if body[:1] == body[-1:] == ' ' and body.strip() else body)}</code>")

    def marked(s: str) -> str:
        s = esc(s)
        for mark, tag in MARKS:
            s = mark.sub(lambda m: tag.format(m.group(1)), s)
        return s

    def link(m) -> str:
        if not SAFE.match(m.group(2)):
            return m.group(0)
        return hold(f'<a href="{esc(m.group(2))}" target="_blank" rel="noreferrer">{marked(m.group(1))}</a>')

    out = marked(LINK.sub(link, SPAN.sub(span, text))).replace("\n", "<br>")
    while HELD.search(out):
        out = HELD.sub(lambda m: held[int(m.group(1))], out)
    return out


def cells(line: str) -> list:
    """One table row's cells, its outer pipes dropped."""
    row = line.strip()
    return [c.strip() for c in row[row.startswith("|"):len(row) - row.endswith("|")].split("|")]


def margin(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def interrupts(line: str) -> bool:
    """Whether a line ends the paragraph above it."""
    # Of lists, only a bullet or a 1. does, so "Steps:" over "2. Ship" reads as one paragraph.
    m = LIST.match(line)
    return bool(FENCE.match(line) or HEAD.match(line) or HR.match(line) or QUOTE.match(line)
                or line.strip() == START or m and line[m.end():].strip() and m.group(3) in (None, "1"))


def item(lines: list, i: int) -> tuple:
    """The list item opening at line i: its own lines, its indent taken off, and the line after it."""
    # A line indented to its words, or one carrying on its paragraph, is still the item's, even past a blank line.
    m = LIST.match(lines[i])
    words = lines[i][m.end():]
    at = len(m.group(1)) + len(m.group(2)) + (1 if not words.strip() or len(m.group(4)) > 4 else len(m.group(4)))
    body, j, fenced = [lines[i][at:] if words.strip() else ""], i + 1, bool(FENCE.match(words))
    while j < len(lines):
        line = lines[j]
        if line.strip() and margin(line) < at and (fenced or not body[-1].strip() or interrupts(line)
                                                     or LIST.match(line)):
            break
        body.append(line[at:] if margin(line) >= at else line.strip())
        fenced ^= bool(FENCE.match(body[-1]))
        j += 1
    while len(body) > 1 and not body[-1].strip():
        body.pop()
        j -= 1
    return body, j


def sentence(lines: list, i: int, out: list) -> bool:
    """Whether the numbered line at i is a sentence, as "1100. It restarts by itself." is."""
    # Its number is not 1, the line after it does not count on from it, and no list above stops just short of it.
    # Steps split by a copy block, 1. then 2., still count.
    m = LIST.match(lines[i])
    if m.group(3) is None or int(m.group(3)) == 1:
        return False
    n = int(m.group(3))
    above = next((got for kind, got in reversed(out) if kind == "ol"), None)
    if above and above[0] + len(above[1]) == n:
        return False
    j = item(lines, i)[1]
    while j < len(lines) and not lines[j].strip():
        j += 1
    after = j < len(lines) and LIST.match(lines[j])
    return not (after and after.group(3) and int(after.group(3)) == n + 1)


def listed(lines: list, i: int) -> tuple:
    """The list opening at line i: whether it counts, its first number, its items, and the line after it."""
    # Blank lines between items keep it one list.
    first = LIST.match(lines[i])
    sort = lambda m: (m.group(3) is not None, m.group(2)[-1])
    items, start = [], int(first.group(3)) if first.group(3) else 0
    while True:
        body, i = item(lines, i)
        items.append(body)
        k = i
        while k < len(lines) and not lines[k].strip():
            k += 1
        m = k < len(lines) and not HR.match(lines[k]) and LIST.match(lines[k])
        if not m or sort(m) != sort(first):
            return first.group(3) is not None, start, items, i
        i = k


def blocks(src: str, top: bool = True) -> list:
    """A reply's blocks, in order, each as (kind, content); a hand-off a paragraph writes follows it."""
    # A label and the move are read at the top alone.
    lines = [re.sub(r"^[ \t]+", lambda m: m.group(0).expandtabs(4), s) for s in src.split("\n")]
    out, i = [], 0
    grid = lambda k: k + 1 < len(lines) and "|" in lines[k] and "|" in lines[k + 1] and GRID.match(lines[k + 1])
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif FENCE.match(line) or line.strip() == START:
            if line.strip() == START:
                shut, drop = (lambda s: s.strip() == END), 0
            else:
                mark = FENCE.match(line).group(1)
                shut = lambda s, mark=mark: re.match(rf"^ {{0,3}}{mark[0]}{{{len(mark)},}} *$", s)
                drop = margin(line)
            body, i = [], i + 1
            while i < len(lines) and not shut(lines[i]):
                body.append(lines[i][min(drop, margin(lines[i])):])
                i += 1
            i += 1
            if line.strip() != START:
                chart = CHART.match(line[FENCE.match(line).end():])
                # A fence right under "Send to session NN.", alone on its line, is that session's words, as between the markers.
                to = not chart and out and out[-1][0] == "p" and SENT_TO.search(out[-1][1])
                out.append(("paste", (to.group(1), "\n".join(body).strip())) if to
                           else ("chart" if chart else "pre", "\n".join(body)))
                continue
            # A copy block under a "Send to session NN." line is for that session's pane.
            last = next((b for b in reversed(out) if b[0] != "hand"), ("", ""))
            above = last[1].split("\n")[-1] if last[0] in ("p", "label") else ""
            to = page.SEND_TO.search(above)
            out.append(("paste", (to.group(1), "\n".join(body).strip())) if to else ("copy", "\n".join(body).strip()))
        elif HR.match(line):
            out.append(("hr", ""))
            i += 1
        elif HEAD.match(line):
            out.append(("h", re.sub(r"(?:^|[ \t]+)#+[ \t]*$", "", HEAD.sub("", line).strip())))
            i += 1
        elif QUOTE.match(line):
            body = []
            while i < len(lines) and lines[i].strip() and (QUOTE.match(lines[i]) or not interrupts(lines[i])):
                body.append(QUOTE.sub("", lines[i], 1))
                i += 1
            out.append(("quote", blocks("\n".join(body), False)))
        elif LIST.match(line) and not sentence(lines, i, out):
            counts, start, items, i = listed(lines, i)
            got = [blocks("\n".join(body), False) for body in items]
            out.append(("ol", (start, got)) if counts else ("ul", got))
        elif INDENTED.match(line):
            body = []
            while i < len(lines) and (INDENTED.match(lines[i]) or not lines[i].strip()):
                body.append(lines[i][4:])
                i += 1
            while body and not body[-1].strip():
                body.pop()
            out.append(("pre", "\n".join(body)))
        elif grid(i):
            rows, i = [cells(line)], i + 2
            while i < len(lines) and lines[i].strip() and "|" in lines[i]:
                rows.append(cells(lines[i]))
                i += 1
            out.append(("table", rows))
        else:
            para, under = [], False
            while i < len(lines) and lines[i].strip():
                if para and UNDER.match(lines[i]):
                    under, i = True, i + 1
                    break
                if para and (interrupts(lines[i]) or grid(i)):
                    break
                # A label alone on its line opens its own block, at the top,
                # even right under the words above: item titles in a row.
                if para and top and LABEL.match(lines[i].strip()):
                    break
                para.append(lines[i].strip())
                i += 1
            text = "\n".join(para)
            if under:
                out.append(("h", text))
            elif top and (m := transcripts.MOVE.match(para[0])):
                # Its move on the label's line, or the lines under it.
                rest = "\n".join(([m.group(1)] if m.group(1) else []) + para[1:])
                out += [("label", "Your move")] + ([("p", rest)] if rest else [])
            elif top and (m := LABEL.match(para[0])):
                # Its words may sit right under it, no blank line between.
                out += [("label", m.group(1))] + ([("p", "\n".join(para[1:]))] if para[1:] else [])
            else:
                out.append(("p", text))
            if out[-1][0] == "p":
                out += [("hand", h) for h in handed(out[-1][1])]
    return out


def handed(text: str) -> list:
    """Each hand-off a paragraph writes, in order, as (how, session, words); a command's session "" is this page's own."""
    found = ([(m.start(), ("type", m.group(2) or "", m.group(1))) for m in TYPED.finditer(text)
                                   if not WARNED.search(text[:m.start()])]
             + [(m.start(), ("answers", m.group(1), "")) for m in VERDICTS.finditer(text)]
             + [(m.start(), ("file", "", m.group(1))) for m in FILED.finditer(text)])
    return [h for _, h in sorted(found)]


def listing(kind: str, got, depth: int, own: str = "") -> str:
    """A list, as the pane numbers it: its own first number, then a, b, c one list down, then i, ii, iii."""
    items = got[1] if kind == "ol" else got
    head = "<ul>"
    if kind == "ol":
        start, last = got[0], got[0] + len(got[1]) - 1
        style = "a" if depth == 1 and start >= 1 else "i" if depth == 2 and start >= 1 and last <= 3999 else ""
        head = f'<ol start="{start}"' + (f' type="{style}"' if style else "") + ">"
    li = lambda b: (inline(b[0][1]) if len(b) == 1 and b[0][0] == "p"
                    else "".join(block(*x, depth=depth + 1, own=own) for x in b))
    return head + "".join(f"<li>{li(b)}</li>" for b in items) + f"</{kind}>"


def block(kind: str, got, depth: int = 0, own: str = "") -> str:
    """One block, drawn; `own` is the number of the session whose page draws it, so its own hand-off reads Send."""
    if kind == "table":
        got, looks = pictures.closest(got)
        row = lambda r, tag: "<tr>" + "".join(f"<{tag}>{pictures.dressed(inline(c), look, tag == 'th')}</{tag}>"
                                              for c, look in zip(got[r], looks[r])) + "</tr>"
        return (f'<div class="fence"><div class="grid"><table class="{pictures.TABLE}"><thead>{row(0, "th")}</thead>'
                f'<tbody>{"".join(row(r, "td") for r in range(1, len(got)))}</tbody></table></div></div>')
    if kind in ("ul", "ol"):
        return listing(kind, got, depth, own)
    if kind == "quote":
        return "<blockquote>" + "".join(block(*b, own=own) for b in got) + "</blockquote>"
    if kind == "hr":
        return "<hr>"
    if kind == "h":
        return f"<h3>{inline(got)}</h3>"
    if kind == "label":
        # An item's title, as "25 · Its title", is its answer: as large as a turn's title.
        return f'<div class="lab{" it" if ITEM.match(got) else ""}">{inline(got)}</div>'
    if kind == "pre":
        return f'<div class="fence">{pictures.tree(got) or f"<pre>{esc(got)}</pre>"}</div>'
    if kind == "chart":
        # charts.js draws the chart right after its source, and hides it.
        return f'<pre class="mmd">{esc(got)}</pre>'
    if kind == "copy":
        return f'<div class="copy"><div class="txt">{esc(got)}</div>{page.CP}</div>'
    if kind == "paste":
        to, words = got
        return (f'<div class="copy to"><div class="txt">{esc(words)}</div>'
                f'{group(sign("type", to, words), to, own)}</div>')
    if kind == "hand":
        return handoff(*got, own=own)
    if kind == "case":
        # An item's case, folded shut under its title, as a run of steps folds.
        key, inner = got
        return (f'<button class="b0 row fold case" data-id="c:{esc(key)}" aria-expanded="false">'
                f'{page.icon("right", 15, "i shut")}{page.icon("down", 15, "i open")}'
                f'<span class="what">Case</span></button>'
                f'<div class="sub" hidden>{"".join(block(*b, own=own) for b in inner)}</div>')
    if got.startswith("Unproven:"):
        return f'<p><span class="unp">Unproven:</span>{inline(got[len("Unproven:"):])}</p>'
    return f"<p>{inline(got)}</p>"


def group(key: str, to: str, own: str = "") -> str:
    """A hand-off's group, one width each (page rules 4 and 40): Copy, Type, then Send, naming its receiver unless `own`."""
    send = (f'<button class="{outside(page.into, to)}" data-send="yes">{page.icon("send", 11)}Send to {to}</button>'
            if to and to != own
            else f'<button class="btn go own" data-send="yes">{page.icon("send", 11)}Send</button>')
    return f'<span class="group" data-hand="{key}">{page.CP}<button class="btn">Type</button>{send}</span>'


def handoff(how: str, to: str, words: str, own: str = "") -> str:
    """A hand-off written inside a paragraph, its buttons under it."""
    # A command: group()'s three. My verdicts: Send answers to NN, greyed while an item there has neither an answer
    # nor a proposal. A file: Copy file, holding its words as they read now.
    key = sign(how, to, words)
    if how == "file":
        text = outside(filed, words)
        return "" if text is None else (f'<div class="hand"><div class="txt" hidden>{esc(text)}</div>'
                                        + page.CP.replace("<span>Copy</span>", "<span>Copy file</span>") + "</div>")
    if how == "answers":
        off = "" if outside(clarify.ready, to) else " disabled"
        return (f'<div class="hand"><span class="group" data-hand="{key}"><button class="{outside(page.into, to)}" '
                f'data-send="yes"{off}>{page.icon("send", 11)}Send answers to {to}</button></span></div>')
    # A command to type sits in a blue-barred block, as a paste does (page rule 49).
    return f'<div class="copy to"><div class="txt">{esc(words)}</div>{group(key, to, own)}</div>'


def filed(path: str):
    """The words of a file a hand-off names while it sits inside the project and reads as text, else None."""
    # A .env file is never read, since it holds secrets: blurb.py refuses one alike.
    root = os.path.realpath(registry.ROOT)
    whole = os.path.realpath(os.path.join(root, path))
    if (not whole.startswith(root + os.sep) or not os.path.isfile(whole)
            or os.path.basename(whole).startswith(".env")):
        return None
    try:
        with open(whole) as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


# Each session's wave_cases(), beside the parsed waves it was made from.
CASES: dict = {}


def wave_cases(nn: str) -> dict:
    # A say-back also numbers from 1. Match the title too, newest wave first.
    import waves
    found = [got for _, path in reversed(waves.waves(nn)) if (got := registry.kept(path, waves.parsed))]
    was, cases = CASES.get(nn, ((), {}))
    if len(was) != len(found) or any(a is not b for a, b in zip(was, found)):
        cases = {}
        for _, its in found:
            for it in its:
                cases.setdefault(case_key(it["n"], it.get("title", "")), it)
        CASES[nn] = (found, cases)
    return cases


# What a drawn turn asked outside its own words, while its thread draws one.
ASKED = threading.local()


def outside(fn, *args):
    """`fn`'s answer, kept beside the turn being drawn, which stands while every such answer does."""
    got = fn(*args)
    if (found := getattr(ASKED, "found", None)) is not None:
        found[fn, args] = got
    return got


# Each session's turn as last drawn: its words and steps, what it asked
# outside them, and its html. The oldest drawn go past TURNS_KEPT.
TURNS: OrderedDict = OrderedDict()
TURNS_KEPT = 4096


def standing(i: int, n: int, t: dict, tag: str, own: str = "") -> str:
    """theirs(), drawn again only once the turn, or what it asked outside itself, moved."""
    said, held = pickle.dumps((n, t, tag), 5), TURNS.get((own, i))
    if held and held[0] == said and all(fn(*args) == got for (fn, args), got in held[1].items()):
        TURNS.move_to_end((own, i))
        return held[2]
    ASKED.found = {}
    try:
        html = theirs(i, n, t, tag, own)
        TURNS[own, i] = (said, ASKED.found, html)
    finally:
        ASKED.found = None
    while len(TURNS) > TURNS_KEPT:
        TURNS.popitem(last=False)
    return html


def case_key(n: str, title: str) -> tuple:
    return n, " ".join(title.split()).casefold()


def unfolded(found: list, own: str, seed: str) -> list:
    # Chat writes the title once. Load waves only for a title missing its
    # case, and key the fold by reply so each keeps its own open state.
    cases, out = None, []
    for i, (kind, got) in enumerate(found):
        out.append((kind, got))
        if not own or kind != "label" or not ITEM.match(got) or found[i + 1:i + 2] == [("label", "Question")]:
            continue
        if cases is None:
            cases = outside(wave_cases, own)
        n, title = got.split("·", 1)
        n = n.strip()
        if it := cases.get(case_key(n, title)):
            parts = [prefix + it[k] for k, prefix in (
                ("question", "**Question**\n\n"), ("decision", ""), ("show", ""),
                ("why", "**Why**\n\n"), ("wrong", "**Wrong if**\n\n")) if it.get(k)]
            out.append(("case", (f"{n}:{seed}", blocks("\n\n".join(parts)))))
    return out


def reply(text: str, own: str = "") -> str:
    found = unfolded(blocks(text), own, mark(text))
    # A copy block repeating the command a hand-off just drew is drawn once.
    def last_hand(b) -> str:
        kind, got = b
        if kind == "hand":
            return got[2].strip()
        items = got[1] if kind == "ol" else got if kind == "ul" else []
        return last_hand(items[-1][-1]) if items and items[-1] else ""
    found = [b for i, b in enumerate(found)
             if not (b[0] == "copy" and i and last_hand(found[i - 1]) == b[1].strip())]
    render = lambda items: "".join(block(*b, own=own) for b in items)
    at = next((i for i, b in enumerate(found) if b == ("label", "Your move")), len(found))
    body = render(found[:at])
    move = f'<div class="move">{render(found[at:])}</div>' if at < len(found) else ""
    # Its type, a chip: yellow when it asks for me, grey for a wait (page rule 48).
    # A hidden ": " follows it, so the text a voice reads or a copy takes is "Ruling: …".
    move = MOVE_TYPE.sub(lambda m: f'{m.group(1)}<span class="chip {m.group(2).lower()}">{m.group(2)}</span>'
                         '<span class="gap">: </span>', move, 1)
    whole = f'<div class="whole"><div class="txt" hidden>{esc(text)}</div>{page.CP}</div>'
    return f'<div class="reply">{whole}{body}{move}</div>'


def sign(how: str, to: str, words: str) -> str:
    return hashlib.sha1(f"{how}\n{to}\n{words}".encode()).hexdigest()[:12]


def handoffs(found: list):
    for kind, got in found:
        if kind == "paste":
            yield ("type", *got)
        elif kind == "hand":
            yield got
        elif kind == "quote":
            yield from handoffs(got)
        elif kind in ("ul", "ol"):
            for item in got[1] if kind == "ol" else got:
                yield from handoffs(item)


def aimed(nn: str, key: str) -> tuple:
    # Newest first. Only the transcript supplies words, never the click.
    path = located(nn, look=True)
    for turn in reversed(transcripts.thread(path).turns if path else []):
        if turn["who"] != "session":
            continue
        said = "\n\n".join(s["t"] for s in turn["steps"] if s["k"] == "text")
        for h in handoffs(blocks(said, False)):
            if sign(*h) == key:
                return h
    return "", "", ""


def hand(nn: str, form: dict):
    get = lambda k: (form.get(k) or [""])[0]
    how, to, words = aimed(nn, get("key"))
    if how == "answers":
        return clarify.take_all(to)
    if how != "type":
        return "That hand-off is no longer in the transcript. Reload the page."
    # Type leaves the words in the pane. Its following Send needs only Return.
    send = get("send") == "yes"
    text = "" if send and get("only") == "return" else words
    return press(to or nn, lambda pane: panes.say(pane, text, enter=send))


# ---- the turns --------------------------------------------------------------------

# A command I typed, or one a page typed for me, reads as a command.
COMMAND = re.compile(r"^(/[\w:-]+)(?=\s|$)\s*([\s\S]*)$")


def tag_of(nn: str) -> str:
    held = registry.entries()
    return plans.label(nn, plans.owners(held)) if nn in held else nn


def worked(seconds: float) -> str:
    s = round(seconds)
    if s < 60:
        return f"{s} s"
    m = round(s / 60)
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60} min"


def thumb(nn: str, at: int, k: int, w: int, h: int) -> str:
    # Reserve its size to keep the transcript still while the picture loads.
    src = f"{serve.address('transcript', nn)}/pic/{at}/{k}"
    size = f' width="{w}" height="{h}"' if w and h else ""
    return (f'<button class="b0 pic" data-src="{src}" aria-label="Picture {k + 1}">'
            f'<img src="{src}"{size} alt="" loading="lazy"></button>')


def number(n: int) -> str:
    return f'<span class="n">#{n}</span>' if n else ""


def mark(html: str) -> str:
    return hashlib.sha1(html.encode()).hexdigest()[:8]


def yours(i: int, n: int, t: dict, nn: str) -> str:
    text = re.sub(r"\[Image #\d+\]\s*", "", t["text"]).strip()
    cmd = COMMAND.match(text)
    content = esc(text)
    if t.get("shell"):
        content = f'<code class="cmd">{content}</code>'
    elif cmd:
        content = f'<code class="cmd">{esc(cmd[1])}</code>' + (f" {esc(cmd[2])}" if cmd[2] else "")
    said = f'<div class="said">{content}</div>' if content else ""
    pics = "".join(thumb(nn, *p) for p in t["pics"])
    # What one of Claude Code's own commands answered, beneath it.
    out = f'<div class="out"><pre>{esc(cut(t["out"]))}</pre></div>' if t.get("out") else ""
    who = f"Session {t['from']} · report" if t["from"] else "You"
    # Mine alone are the lines the up arrow brings back.
    cls = f'turn you{"" if t["from"] else " mine"}'
    inner = (f'<header><b class="by">{esc(who)}</b><span class="at">{esc(t["at"])}</span>{number(n)}</header>'
             f'{said}{out}' + (f'<div class="pics">{pics}</div>' if pics else ""))
    return f'<section class="{cls}" data-i="{i}" data-h="{mark(cls + inner)}">{inner}</section>'


ARROWS = page.icon("right", 15, "i shut") + page.icon("down", 15, "i open")
DETAIL = '<div class="detail" hidden></div>'


def expandable(cls: str, uid: str, body: str, detail: str = DETAIL, title: str | None = None) -> str:
    tip = f' title="{esc(title)}"' if title is not None else ""
    return f'<button class="b0 row {cls}" data-id="{esc(uid)}" aria-expanded="false"{tip}>{body}</button>{detail}'


def row(s: dict) -> str:
    # A skill already has its words. Other details wait for a tap before reading disk.
    uid = s["id"]
    bad = '<span class="bad">failed</span>' if s["err"] else ""
    if s["k"] == "skill":
        args = esc(s["args"])
        head = f'{page.icon("command", 15)}<span class="what">Ran /{esc(s["name"])}</span>'
        if not s["args"]:
            return expandable("did", uid, head, "")
        detail = f'<div class="detail" data-got="1" hidden><div class="k">Its words</div><pre>{args}</pre></div>'
        return expandable("did", uid, head + f'<span class="rest">{args}</span>', detail)
    if s["k"] == "file":
        folder, _, name = s["path"].rpartition("/")
        wrote = s["verb"] == "wrote"
        tail = f'{s["add"]} lines' if wrote else f'+{s["add"]} −{s["del"]}'
        body = (f'{page.icon(s["verb"], 15)}<span class="what">{"Wrote" if wrote else "Edited"} {esc(name)}</span>'
                f'<span class="rest">{esc(folder)}</span><span class="tail">{tail}</span>{bad}')
        return expandable("did", uid, body, title=s["path"])
    tool = s["tool"]
    body = f'<span class="rest">{esc(s["say"])}</span>'
    icon = page.icon(tool, 15)
    if tool not in transcripts.LOUD:
        return expandable("call", uid, icon + body + bad)
    what = "Command" if tool == "command" else "Agent"
    head = f'{icon}<span class="what">{what}</span>'
    return expandable(f"call loud {tool}", uid, head + body + ran(s) + bad) + came_back(s)


# How a call sent to the background ended, as its notice says it.
ENDS = {"completed": "Done", "failed": "Failed", "killed": "Stopped"}
# The harness's words for a command that printed nothing.
QUIET = "(Bash completed with no output)"


def agent_work(s: dict, tool: str) -> str:
    if tool == "agent" and s.get("used"):
        return f'{page.count(s["used"], "step")} · {worked(s.get("took", 0))}'
    return ""


def came_back(s: dict) -> str:
    if s["out"] < 0 or (s["bg"] and not s["done"]):
        return '<div class="peek run"><i></i>Running…</div>'
    if s["bg"]:
        end = ENDS.get(s["done"], s["done"].capitalize())
        if work := agent_work(s, s["tool"]):
            end += " · " + work
        return f'<div class="peek{" bad" if s["done"] in ("failed", "killed") else ""}">{esc(end)}</div>'
    lines, more = s["peek"] or ([], 0)
    if not lines or lines == [QUIET]:
        return '<div class="peek">No output</div>'
    rest = f'<span class="more">+{page.count(more, "line")}</span>' if more else ""
    return f'<div class="peek"><pre>{esc(chr(10).join(lines))}</pre>{rest}</div>'


def ran(s: dict) -> str:
    # A model its call names by family alone reads as that family: Sonnet.
    model, effort = (s or {}).get("ran") or ("", "")
    if not model:
        return ""
    said = outside(models.name, model)
    said = said.capitalize() if said == model and model.isalpha() else said
    return f'<span class="tail">{esc(" · ".join(x for x in (said, effort) if x))}</span>'


def fold(run: list) -> str:
    if len(run) == 1:
        return row(run[0])
    counts = Counter(s["tool"] for s in run)
    words = " · ".join(page.count(n, *WORDS[k]) for k, n in counts.items())
    head = f'{ARROWS}<span class="what">{len(run)} steps</span><span class="rest">{words}</span>'
    sub = f'<div class="sub" hidden>{"".join(map(row, run))}</div>'
    return expandable("fold", "f:" + run[0]["id"], head, sub)


# What a wake from an agent says happened. Any other says how its call ended.
WOKE = {"report": "Report", "message": "Message", "waiting": "Still working"}


def woke(s: dict) -> str:
    # One that brought words unfolds to them, read from disk only then.
    call = s["call"] or {}
    tool = call.get("tool") or ("agent" if s["how"] in WOKE else "other")
    word = WOKE.get(s["how"]) or ENDS.get(call.get("done", ""), "Ended")
    tail = agent_work(call, tool)
    line = f'<div class="wake"><b>{esc(s["at"])}</b><span>{esc(call.get("say") or s["name"] or "A task")}</span></div>'
    what = f'{page.icon(tool, 15)}<span class="what">{word}</span><span class="rest">{esc(tail)}</span>{ran(call)}'
    if not s["has"]:
        return line + f'<div class="row wk {tool}">{what}</div>'
    return line + expandable(f"wk {tool}", s["id"], what + ARROWS)


def stretch(steps: list, own: str = "") -> list:
    # Only the trailing text forms the reply. Earlier text is a running note.
    end = len(steps)
    while end and steps[end - 1]["k"] == "text":
        end -= 1
    out = []
    quiet = lambda s: s["k"] == "call" and s["tool"] not in transcripts.LOUD
    for grouped, run in groupby(steps[:end], quiet):
        if grouped:
            out.append(fold(list(run)))
            continue
        for s in run:
            if s["k"] == "text":
                out.extend(f'<div class="nt">{inline(t) if k == "p" else block(k, t, own=own)}</div>'
                           for k, t in blocks(s["t"], False))
            else:
                out.append(woke(s) if s["k"] == "arrived" else row(s))
    words = "\n\n".join(s["t"] for s in steps[end:])
    if end < len(steps):
        out.append(reply(words, own))
    return out


def theirs(i: int, n: int, t: dict, tag: str, own: str = "") -> str:
    steps, out, cut = t["steps"], [], 0
    for k, s in enumerate(steps + [None]):
        if s is None or s["k"] == "wake":
            out += stretch(steps[cut:k], own)
            out += [woke(s)] if s else []
            cut = k + 1
    took = (t["end"] - t["start"]).total_seconds() if t["start"] and t["end"] else 0
    pieces = "".join(f'<div class="pc" data-h="{mark(p)}">{p}</div>' for p in out)
    return (f'<section class="turn ses" data-i="{i}"><header><b class="by">{esc(tag)}</b>'
            f'<span class="at">{esc(t["at"])}</span>'
            + (f'<span class="at">· worked {worked(took)}</span>' if took >= 1 else "")
            + f'{number(n)}</header><div class="thread">{pieces}</div></section>')


def turned(nn: str, th, claude: str) -> str:
    # A prompt I took back is skipped, as the pane no longer shows it.
    tag = tag_of(nn)
    return "".join(yours(i, n, t, nn) if t["who"] == "you" else standing(i, n, t, tag, nn)
                   for i, t, n in th.numbered(claude == "idle"))


def queued(th) -> str:
    return '<div id="queued">' + "".join(
        f'<section class="turn you queued"><header><b class="by">You</b>'
        f'<span class="at">Queued · it reads this when its turn ends</span></header>'
        f'<div class="said">{esc(s)}</div></section>' for s in (th.waiting() if th else ())) + "</div>"


def running(th, nn: str, now: str) -> str:
    # A server never shows. An agent it waits on inside its turn shows only while it works.
    mine = registry.entries().get(nn)
    rec = registry.claude_records().get(mine.get("session_id")) if mine else None
    steps = th.running(wake.started(rec)) if th and rec else []
    if th and now in ("working", "queued"):
        steps.extend(s for s in th.calls.values() if s["k"] == "call" and s["tool"] == "agent" and s["out"] < 0)
    if not steps:
        return '<div id="running"></div>'
    return (f'<div id="running"><div class="running"><div class="rh"><i></i>{len(steps)} running</div>'
            + "".join(f'<div class="rn">{page.icon(s["tool"], 14)}<span>{esc(s["say"])}</span></div>'
                      for s in steps)
            + "</div></div>")


def state(nn: str) -> str:
    """The session's state, as the rail reads it: working, idle, waiting, closed or gone."""
    # It colours the newest turn's edge, and shows nowhere else: the rail and the tab already wear it.
    mine = registry.entries().get(nn)
    rec = registry.claude_records().get(mine.get("session_id")) if mine else None
    return page.shown(nn, mine, rec)[1] if mine else "gone"


# ---- the page, and what it asks for -------------------------------------------------

# Claude Code's own commands that need no picker, after my skills in the /
# menu, each in its docs' words.
COMMANDS = [("clear", "Start a new conversation with empty context."),
            ("compact", "Free up context by summarizing the conversation so far."),
            ("context", "Visualize current context usage as a colored grid.")]


def outside_line(rec: dict) -> list:
    # A number its AI never tells is left out.
    got = outside_talk.running(rec)
    if not got:
        return []
    name, effort, used, five = got
    left, reset = ais.left().get(rec["ai"], (None, 0))
    out = [f"ctx:{used:.0f}%"] if used is not None else []
    out += [f"5h:{five[0]:.0f}%({draw.clock(five[1], '%I:%M%p')})"] if five else []
    out += [f"7d:{100 - left}%({draw.clock(reset or None, '%a %I:%M%p')})"] if left is not None else []
    return [f"[{rec['ai']}] {rec.get('title', '')} · {name} {effort}".strip(), "  ".join(out)]


def meter(nn: str) -> str:
    try:
        with open(os.path.join(registry.folder(nn), registry.STATUSLINE)) as f:
            lines = [transcripts.ANSI.sub("", line).strip() for line in f.read().splitlines()]
    except OSError:
        lines = outside_line(registry.entries().get(nn) or {})
    return '<div class="meter" id="meter">' + "".join(f"<div>{esc(line)}</div>" for line in lines if line) + "</div>"


def cut(text: str) -> str:
    return text if len(text) <= SHOWN else text[:SHOWN] + "\n…"


def detail(nn: str, uid: str) -> str:
    path = located(nn)
    step = transcripts.thread(path).calls.get(uid) if path else None
    if not step:
        return '<div class="k">Not in this transcript</div>'
    if step["k"] in ("wake", "arrived"):
        words = transcripts.brought(path, step)
        return (f'<div class="reply">{"".join(block(*b, own=nn) for b in blocks(cut(words)))}</div>' if words
                else '<div class="k">It brought nothing to read</div>')
    name, got, back = transcripts.call_of(path, step)
    part = lambda k, text: f'<div class="k">{k}</div><pre>{esc(cut(str(text)))}</pre>'
    if step["k"] == "file":
        edits = got.get("edits") if name == "MultiEdit" else [got] if name == "Edit" else []
        out = "".join(part("Before", e.get("old_string", "")) + part("After", e.get("new_string", ""))
                      for e in edits if isinstance(e, dict))
        if name == "Write":
            out = part("Its first lines", "\n".join(str(got.get("content", "")).split("\n")[:60]))
        elif name == "NotebookEdit":
            out = part("After", got.get("new_source", ""))
        return out + (part("What came back", back) if step["err"] and back else "")
    sent = transcripts.went_in(name, got)
    # A background agent reports later, at its wake.
    if step.get("tool") == "agent" and step.get("bg"):
        return part("What went in", sent)
    pics = [(step["out"], k, *transcripts.dimensions(s))
            for k, s in enumerate(transcripts.images(transcripts.record(path, step["out"])))] if step["pics"] else []
    said = back if back else "A picture." if pics else "Still running." if back is None else "Nothing."
    # A running call needs a fresh result on every redraw while open.
    live = '<i data-live hidden></i>' if back is None and not pics else ""
    return ((part("What went in", sent) if sent else "") + part("What came back", said) + live
            + (f'<div class="pics small">{"".join(thumb(nn, *p) for p in pics)}</div>' if pics else ""))


def picture(nn: str, at: str, k: str):
    path = located(nn)
    found = transcripts.images(transcripts.record(path, int(at))) if path and at.isdigit() else []
    if not k.isdigit() or int(k) >= len(found):
        return b"", "text/plain; charset=utf-8"
    s = found[int(k)]
    try:
        return base64.b64decode(str(s.get("data", ""))), str(s.get("media_type") or "image/png")
    except ValueError:
        return b"", "text/plain; charset=utf-8"


def answer(nn: str, rest: str, query: str):
    """One of the page's parts: /pane, /step/ID, /pic/AT/K."""
    if rest == "/pane":
        return offer(nn)
    if m := re.fullmatch(r"/step/([\w-]+)", rest):
        return detail(nn, m.group(1))
    if m := re.fullmatch(r"/pic/(\d+)/(\d+)", rest):
        return picture(nn, m.group(1), m.group(2))
    return None


# ---- what only its pane shows: a suggested reply, a dialog ------------------------------

# A dialog's choice, as "❯ 1. Yes", the arrow on the one picked.
CHOICE = re.compile(r"^\s*(?:❯\s*)?([1-9])\.\s+(.*?)(?:\s+·)?\s*$")
# A rule across the pane: above its prompt, beneath it, and above a dialog.
RULE = re.compile(r"^\s*─{8,}")
# The dashes around a command a permission dialog quotes.
DASHED = re.compile(r"^\s*╌{8,}$")
# The grey Claude Code draws a choice's note in, beneath its label.
GREY = "153,153,153"
# The choice that opens a field inside a question's dialog, for my own words.
FREE = "Type something."
# A permission dialog's foot, when its last choice, No, carries my reason.
AMEND = "Tab to amend"
# The mode on the pane's foot, as "⏵⏵ auto mode on" or "⏸ plan mode on".
MODE = re.compile(r"(?:⏸|⏵⏵)\s+(.+?)\s+on\b")


def pane_of(nn: str) -> str:
    """Session NN's pane, read as a page reads it, at most panes.FRESH old."""
    mine = registry.entries().get(nn)
    rec = registry.claude_records().get(mine.get("session_id")) if mine else None
    return panes.pane(mine, int(rec["pid"]), panes.FRESH) if rec else ""


def screen(nn: str) -> list:
    """Session NN's pane, as iTerm draws it: each line as runs of one look."""
    pane = pane_of(nn)
    return iterm.screen(pane) if pane else []


def text_of(runs: list) -> str:
    return "".join(r[0] for r in runs).rstrip()


def hint(lines: list) -> str:
    """The reply Claude Code suggests: faint text alone on its prompt, between the rules above and beneath it."""
    # Words typed there, in the pane, mean none.
    texts = [text_of(runs) for runs in lines]
    at = next((i for i in range(len(texts) - 1, 0, -1)
               if texts[i].lstrip().startswith("❯") and RULE.match(texts[i - 1])), -1)
    faint, typed = [], ""
    for i in range(at, len(lines)) if at > 0 else ():
        if i > at and RULE.match(texts[i]):
            break
        faint.append("".join(t for t, _, dim in lines[i] if dim))
        typed += "".join(t for t, _, dim in lines[i] if not dim)
    return "" if typed.replace("❯", "").strip() else " ".join(" ".join(faint).split())


def ask(lines: list) -> tuple:
    """A dialog waiting at the screen's foot: its words, its choices as [number, label, note], and its foot."""
    # Nothing, unless its foot says how to close it.
    texts = [text_of(runs) for runs in lines]
    first = next((i for i in range(len(texts) - 1, -1, -1)
                  if (m := CHOICE.match(texts[i])) and m.group(1) == "1"), -1)
    if first < 0:
        return [], [], ""
    top = next((i for i in range(first - 1, -1, -1) if RULE.match(texts[i])), -1)
    words = [t.strip() for t in texts[top + 1:first] if t.strip() and not DASHED.match(t)]
    choices, foot = [], ""
    for runs, t in zip(lines[first:], texts[first:]):
        m = CHOICE.match(t)
        if m and int(m.group(1)) == len(choices) + 1:
            # "Yes, and switch to auto mode · auto mode handles…": its label, then its note.
            label, _, note = m.group(2).partition(" · ")
            choices.append([m.group(1), label, note])
        elif not t.strip() or RULE.match(t):
            continue
        elif len(t) - len(t.lstrip()) < 3:
            foot = t.strip()
            break
        else:
            k = 2 if all(c == GREY for s, c, _ in runs if s.strip()) else 1
            choices[-1][k] = f"{choices[-1][k]} {t.strip()}".strip()
    return (words, choices, foot) if "Esc" in foot else ([], [], "")


def mode(lines: list) -> str:
    """The session's mode, as its pane's foot names it, "mode" dropped: auto, manual, plan, accept edits."""
    # Hidden under a dialog: nothing.
    found = [m.group(1) for runs in lines if (m := MODE.search(text_of(runs)))]
    return found[-1].removesuffix(" mode") if found else ""


# A session waiting with no choices to read: a panel, as /usage opens. Close
# is Escape there.
PANEL = ('<div class="ask"><div class="q">A panel waits in its pane.</div>'
         '<button class="b0 ch shut"><span>Close</span></button></div>')


def offer(nn: str):
    # Read off the draw queue so no page waits on iTerm.
    now = status(nn)
    pane = pane_of(nn) if now in ("idle", "shell", "busy", "waiting") else ""
    return serve.Typing(lambda: offered(now, iterm.screen(pane) if pane else []))


def offered(now: str, lines: list) -> str:
    words, choices, _ = ask(lines) if now == "waiting" else ([], [], "")
    tip = hint(lines) if now == "idle" and not choices else ""
    shown = [c for c in choices if c[1] != FREE]
    # Scroll long previews separately so the choices stay visible.
    above = PANEL if now == "waiting" else ""
    if shown:
        context = f'<div class="ctx">{esc(chr(10).join(words[:-1]))}</div>' if words[1:] else ""
        question = esc(words[-1]) if words else ""
        above = f'<div class="ask">{context}<div class="q">{question}</div>'
        for n, label, note in shown:
            extra = f"<small>{esc(note)}</small>" if note and note != label else ""
            above += f'<button class="b0 ch" data-n="{n}"><b>{n}</b><span>{esc(label)}{extra}</span></button>'
        above += "</div>"
    elif tip:
        above = f'<button class="b0 hint" data-text="{esc(tip)}"><span>{esc(tip)}</span><kbd>Tab</kbd></button>'
    at = mode(lines)
    return (f'<div id="offer">{above}</div>'
            + (f'<button class="b0 mode" id="mode" title="Shift+Tab: its next mode">{esc(at)}</button>' if at else ""))


def amend(nn: str, pane: str, line: str) -> str:
    """My own words into a waiting dialog's own field: its "Type something." picked, else its last choice, No."""
    _, choices, foot = ask(screen(nn))
    free = next((n for n, label, _ in choices if label == FREE), "")
    if free:
        done = panes.say(pane, free, enter=False) and panes.say(pane, line, by="")
    elif AMEND in foot and choices and choices[-1][1].startswith("No"):
        done = panes.press(pane, *["down"] * (len(choices) - 1), "tab") and panes.say(pane, line, by="")
    else:
        return "This dialog takes no words. Tap one of its choices."
    return "" if done else page.gone(nn)


# ---- the box I type into ---------------------------------------------------------------

# Check on the draw queue, then type off it so iTerm cannot hold up other pages.
# Shift+Tab changes modes but would answer a waiting dialog.
TYPABLE = ("idle", "shell", "busy")


def press(nn: str, action, allowed: tuple = TYPABLE):
    why, _, pane = page.typable(nn, allowed, show=True)
    return why or serve.Typing(lambda: "" if action(pane) else page.gone(nn))


def moved(nn: str):
    return press(nn, lambda pane: panes.press(pane, "shift-tab"))


def stop(nn: str):
    if status(nn) != "busy":
        return f"Session {nn} is not working. Nothing was stopped."
    return press(nn, lambda pane: panes.press(pane, "escape"), ("busy",))


def shut(nn: str):
    if status(nn) != "waiting":
        return f"Nothing waits in session {nn}. Nothing was pressed."
    return press(nn, lambda pane: panes.press(pane, "escape"), ("waiting",))


def answered(nn: str, n: str):
    if not re.fullmatch(r"[1-9]", n):
        return f"{n or 'A blank'} is not a choice from 1 to 9. Nothing was typed."
    if status(nn) != "waiting":
        return f"No dialog waits in session {nn}. Nothing was typed."
    return press(nn, lambda pane: panes.say(pane, n, enter=False), ("waiting",))


def take(nn: str, form: dict):
    get = lambda k: (form.get(k) or [""])[0]
    act = get("act")
    if act == "hand":
        return hand(nn, form)
    if act == "advise":
        return advisor.take(nn, form)
    if act == "answer":
        return answered(nn, get("n"))
    key = {"mode": moved, "stop": stop, "close": shut}.get(act)
    if key:
        return key(nn)
    if act != "send":
        return f"This page takes no {act or 'unnamed'} press. Nothing was typed."
    text, files = get("text").strip(), list(zip(form.get("name", []), form.get("data", [])))
    if not text and not files:
        return "There were no words or files to send. Nothing was typed."
    # A dialog waiting takes my words into its own field. A sender that
    # cannot see it, as my app chat, says plain=yes, and is refused instead.
    asked = status(nn) == "waiting"
    if asked and get("plain") == "yes":
        return f"Session {nn} has a question open; answer it first."
    why, _, pane = page.typable(nn, ("waiting",) if asked else TYPABLE, show=True)
    if why:
        return why
    try:
        paths = [sent.keep(nn, name, data) for name, data in files]
    except (OSError, ValueError):
        return "A file could not be kept. Nothing was typed."
    line = " ".join([text] + paths if text else paths)
    if asked:
        return serve.Typing(lambda: amend(nn, pane, line))
    return serve.Typing(lambda: "" if panes.say(pane, line, by="") else page.gone(nn))


BOX = """<div class="box" id="box"><div class="menu" id="menu" hidden></div><div id="offer"></div>
<div class="att" id="att" hidden></div><p class="why" id="why" hidden></p>
<div class="line"><textarea id="words" rows="1" placeholder="Type or dictate" aria-label="A line for session {nn}"></textarea>
<button class="b0 send" id="send" disabled>Send</button></div>
<input id="pick" type="file" multiple hidden></div>"""

# The Info tab at the top right, and its panel: the status line, what the
# session waits on and runs, the keep-warm line, the stall alarm, four arrows, the mode and the paperclip.
INFO = """<div class="inf" id="inf"><button class="b0 itab" id="itab" aria-label="Info" title="Info" aria-expanded="false">{info}</button>
<div class="rows">{meter}<div id="waits">{waits}</div><div id="warm">{warm}</div><div id="alarm">{alarm}</div>
<div class="moves"><button class="b0" id="first" aria-label="First message" title="First message" disabled>{first}</button>
<button class="b0" id="prev" aria-label="Previous prompt" title="Previous prompt" disabled>{up}</button>
<button class="b0" id="next" aria-label="Next prompt" title="Next prompt" disabled>{down}</button>
<button class="b0" id="last" aria-label="Last message" title="Last message" disabled>{last}</button></div>
<button class="b0 item" id="mode" title="Shift+Tab: its next mode" hidden>{play}<span>Mode</span><b id="modev"></b></button>
<button class="b0 item" id="clip">{clip}<span>Attach a photo or a file</span></button></div></div>"""


def info_row(label: str, note: str = "", value: str = "", fail: bool = False) -> str:
    small = f"<small>{esc(note)}</small>" if note else ""
    bold = f"<b>{esc(value)}</b>" if value else ""
    return f'<div class="warm{" fail" if fail else ""}"><span>{label}</span>{small}{bold}</div>'


def clock(at: float) -> str:
    return time.strftime("%H:%M", time.localtime(at))


def warmth(nn: str) -> str:
    rec = registry.entries().get(nn)
    if not rec or ais.company(rec) != "claude":
        return info_row("Keep-warm", "none: for Claude alone" if rec else "no session")
    at, why, fail = warm.next_line(nn, rec)
    if fail:
        return info_row("Keep-warm", f'{clock(fail["at"])} · {fail["why"]}', "Failed", True)
    return info_row("Keep-warm", value=clock(at)) if at else info_row("Keep-warm", f"none: {why}")


def alarm(nn: str) -> str:
    got = stall_alarm.next_for(nn)
    if not got:
        return info_row("Stall alarm", "none: you turned it off" if stall_alarm.off(nn) else "none planned")
    to = "types here" if nn in got["to"] else f"types to session {got['to'][0]}"
    about = "" if nn in got["about"] else f", about session {got['about'][0]}"
    return info_row("Stall alarm", to + about, clock(max(got["at"], time.time())))


def waits(nn: str) -> str:
    """One row for each thing session NN waits on or runs, with since when: its turn, its sessions, then its shells."""
    # A test, proof, push or deploy shows on its Tests tab alone.
    tab, turn, rows, said = page.tool("tests-page"), in_line.of(nn), [], []
    if turn:
        n = turn["before"]
        note = ("behind another test file" if n is None else f"behind {page.count(n, 'run')}" if n
                else "next, behind the run in its turn")
        rows.append(info_row("In line", note, clock(turn["at"])))
    for s in sorted(tab.shells_of(nn), key=lambda s: s["at"]):
        names = transcripts.waits_on(s["cmd"])
        if names is not None and (names := names or awaited.of(nn)):
            if names not in said:
                said.append(names)
                rows.append(info_row("Waits on", follow.said(names), clock(s["at"])))
        elif s["pid"] not in turn.get("tops", ()):
            rows.append(info_row("Shell", s["what"] + (", its session gone" if s["stopped"] else ""), clock(s["at"])))
    if not said and (names := awaited.of(nn)):
        mine = registry.entries().get(nn) or {}
        rec = registry.claude_records().get(mine.get("session_id")) or {}
        rows.append(info_row("Waits on", follow.said(names), clock((rec.get("statusUpdatedAt") or rec.get("updatedAt") or 0) / 1000)))
    return "".join(rows)


def waiting() -> tuple:
    """What every session waits on and runs, which no file carries whole."""
    return awaited.drawn(), in_line.line(), page.tool("tests-page").shells_shown()


def rings() -> str:
    """What the stall alarm types next, which no file carries."""
    return repr(stall_alarm.NEXT)


# ---- the look: page.py's tokens, then the transcript's own -----------------------------

STYLE = "<style>\n" + page.shared("transcript.css") + "</style>\n"
# A chart wears the clarify page's look: the shell's #items rules for a
# chart and its legend, on this page's .tx.
CHART_LOOK = page.whole(page.shared("shell.css"), r"#items \.(chart|legend|lg)\b").replace("#items", ".tx") + "\n"


# 1100 redraws the whole page. live.js patches just the changed pieces so
# folds, selection, scroll and drafts survive as the turn grows.
ICONS = {name: page.icon(name, 16) for name in ("info", "clip", "play")}
ICONS.update({name: page.icon(name, 20) for name in ("first", "up", "down", "last")})


def drawn(nn: str) -> str:
    path = located(nn, look=nn not in ENDED)
    th = transcripts.thread(path) if path else None
    empty = f"Session {nn} has no transcript." if not path else "Nothing said yet."
    now, claude = state(nn), status(nn)
    menu = [(name, re.split(r"(?<=\.)\s", said, maxsplit=1)[0]) for name, said, _ in skills_page.heads()] + COMMANDS
    steers = " data-steers" if page.into(nn) == "btn ask" else ""
    adv = advisor.seat(nn)
    mine = (registry.entries().get(nn) or {}).get("session_id", "")
    data = json.dumps({"base": serve.address("transcript", nn), "skills": menu,
                       "icons": {"file": page.icon("read", 18), "x": page.icon("close", 16)}}).replace("</", "<\\/")
    # Load the scripts before the box so it can take focus before first paint.
    script = lambda name: f'<script src="{live.src(name)}"></script>\n'
    info = INFO.format(**ICONS, meter=meter(nn), waits=waits(nn), warm=warmth(nn), alarm=alarm(nn))
    panel = f'<div class="tp">{live.part("The panel", advisor.drawn, nn)}' if adv else ""
    turns = live.part("The turns", turned, nn, th, claude) if th else ""
    body = (live.watch(mine) + script("transcript.js") + script("advisor.js") + page.ZOOM + script("charts.js")
            + STYLE + CHART_LOOK
            + f'<div class="tx" id="tx" data-state="{esc(now)}" data-claude="{esc(claude)}"'
            f' data-t="{esc(os.path.basename(path))}"{steers}><div class="ip">{info}{panel}'
            f'<div class="scroll" id="scroll"><div id="turns">{turns}</div>{running(th, nn, now)}{queued(th)}'
            f'{page.blank(empty)}</div><div class="tsb" id="tsb" aria-hidden="true"><i></i></div>'
            f'{"</div>" if adv else ""}</div>{BOX.format(nn=nn)}</div>'
            f'<div class="viewer" id="viewer" hidden><img alt=""><button class="b0 shut" aria-label="Close">'
            f'{page.icon("close", 20)}</button></div>' + page.ANYWHERE + page.COPY
            + f'<script type="application/json" id="tdata">{data}</script>\n')
    return page.render(f"{nn}-transcript", [("", body)], refresh=0)


def files(nn: str) -> list:
    """Every file whose write can move session NN's tab."""
    # Watch the folder until the transcript exists. Agents can publish
    # their models later, so keep watching unresolved calls too.
    held = registry.entries()
    path = located(nn)
    out = registry.watched(list(held))
    if talk := outside_talk.sources(held.get(nn)):
        out += talk
    elif path and os.path.exists(path):
        out += [path, *transcripts.awaited(path, transcripts.thread(path))]
    elif path:
        out.append(os.path.dirname(path))
    out += [os.path.join(registry.folder(nn), registry.STATUSLINE), warm.STATE, stall_alarm.STATE]
    out += [os.path.join(registry.folder(n), plans.PLAN) for n in held]
    out += [skills_page.SKILLS] + [os.path.join(skills_page.SKILLS, s, "SKILL.md")
                                   for s in registry.listing(skills_page.SKILLS)]
    return out + (advisor.files(nn) if advisor.seat(nn) else [])


def panes_open():
    # A pane closing moves the newest turn's edge, and no file carries it.
    found = panes.LAST[1]
    return None if found is None else sorted(found)


# The page's contract, lib/live.py's: its address, its draw, its files, its look, its take.
LIVE = live.Page(serve.address("transcript", r"(\d{2})"), drawn, files=files, looks=[panes_open, rings, waiting], take=take)
