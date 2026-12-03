#!/usr/bin/env python3
"""transcript-page.py — one session's whole transcript, as its Transcript tab draws it.

1100 draws it at /p/transcript/NN, a tab in every place, on my Mac and
my phone. lib/transcripts.py reads it from disk, and numbers every turn
as transcript.py's copy numbers it, so I can point at one. An ended
session's still draws, found by its title.

My turns are edged white. One of Claude Code's own commands I typed, as
/context, reads as a turn of mine, uncounted, with what it answered grey
beneath it, its colours stripped. So does a line I typed after !, as
! kill 75163, with what the shell printed. The session's newest turn, while nothing
follows it, is edged by its state, the colours 1100's rail wears: green
while it works, red once it stops. Its older turns are edged grey.

Inside a session's turn, what it said and what it did keep their order:
its notes draw as its reply does, without the card, and each skill it ran
and each file it wrote is a line of its own. Each command and each agent
is a line of its own too, its kind named, with what came back beneath it,
as my terminal shows it: a command's first lines, an agent's running or
how it ended. An agent's line ends with the model and effort it ran on,
and so does the line its report wakes. Every other tool call folds, a run of them into one line,
and unfolds to each call. Any call unfolds to what went in and what came
back, read from disk only then; an agent sent to the background, to what
went in alone. Its last words are its reply, drawn as a card, its move
marked, and its Copy at the top right takes them whole. A table in it,
or in an agent's report, draws as a grid, scrolling sideways when wider
than the card. A list keeps the numbers the pane
shows, across the blank lines between its items. A line opening on a
number alone, as "1100. It restarts by itself.", reads as its sentence.
A mermaid fence draws as its chart, charts.js's, as the clarify page
draws one; a chart that cannot draw shows its source. A clarify item it names
by its title alone wears Case beneath it, folded shut: a tap opens its
question, picture, Why and Wrong if, from its wave, under that title alone.
Its thinking and the harness's notices never show.

A copy block wears Copy. A hand-off, in one of talking.md's shapes, wears
one group: Copy, Type, then Send, naming its receiver unless it is this
session. A copy block under "Send to session 12." types its words into
12's pane; "Type `/9-session-stop`." types the command here, and "... in
session 20." into 20's. Each press reads the words again from the
transcript. "Send my verdicts on session 02's page." wears Send answers to
02 alone, greyed while an item there has neither an answer nor a
proposal. "Paste `path` into ChatGPT." or "into Muse." wears Copy file. A Send into a
session steering others, a team lead or the advisor, is gold.

A turn can wake without me: an agent's report, or a command it left
running ending, a drive's wait. Each wake draws a line across the turn,
its time and what woke it, then what happened: an agent's report unfolds
from there. What follows reads as a stretch of its own, its last words
its own card. The turn keeps its one number, as the copy numbers it. An
agent's report read while the session worked draws the same line where it
arrived, and splits nothing.

While anything it sent to the background runs, the foot counts and names
each one. Once nothing runs, or the session is gone, the count goes.

It opens at its newest turn, and moves as the session writes, never on a
clock: only the pieces that moved are put in place, so what I unfolded,
highlighted, where I scrolled and what I typed all stay. A call I
unfolded while it ran shows what came back once it ends.

The advisor's alone wears the Advise tab at its top left, opening every
session to advise on or follow: advisor-page.py's panel, its
presses taken there.

On my Mac and my phone alike, the box I type into sits pinned beneath
it: the text and Send. On my phone, the text takes the whole width, two
lines tall, its hint short, and Send sits on a line beneath it, at its
end. On my Mac, a letter or a paste
anywhere on the page, or on 1100's home around it, lands in the box.
On my Mac, the box holds the cursor, so a dictation tool always finds
it: it takes it when the page shows, and back after a click on the page
or on home around it, unless text stays highlighted, or another field
or page beside it holds the cursor. After a click on the page, it waits
half a second, so a double or triple click highlights first. Send types the line into the session's
pane, as panes.say types, then presses Return, so a press and my typing
do the same. A file from the paperclip is kept in the session's own
folder, under sent/, and its path follows my words on the line. A line
typed while the session works waits, queued, at the transcript's foot,
until it reads it. A pane gone, or Claude gone, refuses in one sentence,
and nothing is typed. On my Mac, Return sends too, and
Shift+Return adds a line. My phone sends only
from Send. Dictation is the keyboard's own
mic key: a home-screen web app cannot start it from a page's button.

A / opening the box lists every skill above it, each with its first
sentence, then Claude Code's own commands that need no picker, and
narrows them as I type. A tap, Tab or Return fills one in. On my Mac, the
up arrow in an empty box brings back my last line, again the one before,
and the down arrow returns. A picture pasted there, on my Mac or my
phone, is held as the paperclip holds it.

While the session works, an empty box's Send reads Stop. A press is
Escape in its pane, and the turn stops. Send and Stop are the largest
controls on the line, after the text.

The Info tab, at the top right, opens a panel down the right side, each
device keeping whether it is open. It keeps everything else off the line,
so the text has the room. It holds what the session's status line last
printed, whole. Then the keep-warm line: when lib/warm.py types its next
one, why none goes, or, red, why its last one failed. Then four arrows:
the first message; my turns, up and down, landing each at the top; the
last message. Up takes the nearest of my turns starting above the
transcript's top edge; down, the nearest starting below it, and past my
last, the transcript's foot. With none that way, an arrow greys. Then its
mode, as its pane's foot names it: a tap is Shift+Tab there, the next
mode. Then the paperclip.

Once a turn ends, the reply Claude Code suggests, faint in its pane,
shows above the box: a tap, or Tab on my Mac, fills the box with it,
wherever on the page or on 1100's home around it the Tab lands. A
dialog waiting in the pane shows above the box instead, its words and
each choice a button: a tap types the choice's number, as my keyboard
would. Its words scroll on their own, a file's preview among them, so its
question and its choices always show. A panel with no choices, as /usage
opens, shows Close, which is Escape there. Send, meanwhile, types my own
words into the dialog's own field: its "Type something.", else the reason
a No carries. 1100 reads all of it off the pane's screen, through iTerm,
only when the session's state moves, and never while its tab is hidden:
a hidden tab reads it once it shows.

On the contract, lib/live.py's, 1100 draws the whole page, drawn(), each
time a file files() names moves, and puts in place only what changed: its
script is .claude/pages/scripts/transcript.js. My unsent words wait on my device,
under the session's id, never its number.

sessions-dashboard.py routes its addresses. Imported, never run.
"""

import base64
import glob
import hashlib
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import iterm  # noqa: E402
import live  # noqa: E402
import models  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import pictures  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import transcripts  # noqa: E402
import wake  # noqa: E402
import warm  # noqa: E402

esc = page.esc

# 1100/skills reads every skill's head. The / menu lists the same.
skills_page = page.tool("skills-page")
# A session's waves are read and sent the clarify page's own way.
clarify = page.tool("clarify-page")
# The advisor's panel: advisor-page.py's.
advisor = page.tool("advisor-page")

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
    """Session NN's transcript: its record's while it is registered, even
    before its first word, else the newest one titled with its number, as
    `look` last found it."""
    rec = registry.entries().get(nn)
    if rec:
        return rec.get("transcript", "")
    at, path = ENDED.get(nn, (0.0, ""))
    if look and time.time() - at > LATELY:
        path = transcripts.find(nn)[0]
        ENDED[nn] = (time.time(), path)
    return path


def status(nn: str) -> str:
    """Claude Code's word for session NN, read from its record alone:
    busy, idle, shell or waiting, else nothing."""
    sid = (registry.entries().get(nn) or {}).get("session_id")
    for base in registry.LIVE if sid else ():
        for f in glob.glob(os.path.expanduser(f"{base}/sessions/*.json")):
            try:
                with open(f) as fh:
                    d = json.load(fh)
            except (OSError, ValueError):
                continue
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
# A hand-off written inside a paragraph, in one of talking.md's shapes: a
# command to type, here or in session 20; my verdicts on a session's page;
# a file to paste elsewhere.
TYPED = re.compile(r"\btype `([^`\n]+)`(?: here| in session (\d{2}))?(?=[.,;:]|[ \t]*(?:\n|$))", re.I)
VERDICTS = re.compile(r"\bsend my verdicts on session (\d{2})['’]s page\b", re.I)
FILED = re.compile(r"\bpaste `([^`\n]+)` into\b", re.I)
LABEL = re.compile(r"^\*\*([^*\n]+)\*\*$")
# A label that is an item's title: its number, then its answer.
ITEM = re.compile(r"\d+ · ")
# Your move's type, opening its first paragraph.
MOVE_TYPE = re.compile(r"(<div class=\"lab\">Your move</div><p>)(Ruling|Action|Answer|Wait):\s*")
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
    """Whether a line ends the paragraph above it. Of lists, only a bullet
    or a 1. does, so "Steps:" over "2. Ship" reads as one paragraph."""
    m = LIST.match(line)
    return bool(FENCE.match(line) or HEAD.match(line) or HR.match(line) or QUOTE.match(line)
                or line.strip() == START or m and line[m.end():].strip() and m.group(3) in (None, "1"))


def item(lines: list, i: int) -> tuple:
    """The list item opening at line i: its own lines, its indent taken off,
    and the line after it. A line indented to its words, or one carrying on
    its paragraph, is still the item's, even past a blank line."""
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
    """Whether the numbered line at i is a sentence, as "1100. It restarts
    by itself." is: its number is not 1, the line after it does not count
    on from it, and no list above stops just short of it. Steps split by a
    copy block, 1. then 2., still count."""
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
    """The list opening at line i: whether it counts, its first number, its
    items, and the line after it. Blank lines between items keep it one list."""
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
    """A reply's blocks, in order: (kind, text); a list's (kind, (start,
    items)), each item its own blocks; a quote's (kind, blocks); a table's
    (kind, rows), its head first; a paste's (kind, (session, words)); or,
    after a paragraph, each hand-off it writes, (kind, (how, session,
    words)). A label and the move are read at the top alone."""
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
                out.append(("chart" if chart else "pre", "\n".join(body)))
                continue
            # A copy block under "Send to session 12." is for 12's pane.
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
    """Each hand-off a paragraph writes, in order, as (how, session, words):
    a command to type, its session "" for this page's own; my verdicts on
    a session's page; a file to paste elsewhere."""
    found = ([(m.start(), ("type", m.group(2) or "", m.group(1))) for m in TYPED.finditer(text)]
             + [(m.start(), ("answers", m.group(1), "")) for m in VERDICTS.finditer(text)]
             + [(m.start(), ("file", "", m.group(1))) for m in FILED.finditer(text)])
    return [h for _, h in sorted(found)]


def listing(kind: str, got, depth: int, own: str = "") -> str:
    """A list, as the pane numbers it: from its own first number, then a,
    b, c one list down, then i, ii, iii. `own` is block()'s."""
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
    """One block, drawn. `own` is the number of the session whose page
    draws it, so its own hand-off reads Send, as group() says."""
    if kind == "table":
        row = lambda r, tag: "<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in r) + "</tr>"
        return (f'<div class="fence"><div class="grid"><table class="{pictures.TABLE}"><thead>{row(got[0], "th")}</thead>'
                f'<tbody>{"".join(row(r, "td") for r in got[1:])}</tbody></table></div></div>')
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
    """A hand-off's group, one width each (page rules 4 and 40): Copy, Type,
    then Send, naming its receiver unless it is this page's own session,
    `own`, and wearing its colour. The group names the hand-off by its key
    alone."""
    send = (f'<button class="{page.into(to)}" data-send="yes">{page.icon("send", 11)}Send to {to}</button>'
            if to and to != own
            else f'<button class="btn go own" data-send="yes">{page.icon("send", 11)}Send</button>')
    return f'<span class="group" data-hand="{key}">{page.CP}<button class="btn">Type</button>{send}</span>'


def handoff(how: str, to: str, words: str, own: str = "") -> str:
    """A hand-off written inside a paragraph, its buttons under it. A
    command: group()'s three. My verdicts: Send answers to NN, greyed while
    an item there has neither an answer nor a proposal. A file: Copy file,
    holding its words as they read now."""
    key = sign(how, to, words)
    if how == "file":
        text = filed(words)
        return "" if text is None else (f'<div class="hand"><div class="txt" hidden>{esc(text)}</div>'
                                        + page.CP.replace("<span>Copy</span>", "<span>Copy file</span>") + "</div>")
    if how == "answers":
        off = "" if clarify.ready(to) else " disabled"
        return (f'<div class="hand"><span class="group" data-hand="{key}"><button class="{page.into(to)}" '
                f'data-send="yes"{off}>{page.icon("send", 11)}Send answers to {to}</button></span></div>')
    # A command to type sits in a blue-barred block, as a paste does (page rule 49).
    return f'<div class="copy to"><div class="txt">{esc(words)}</div>{group(key, to, own)}</div>'


def filed(path: str):
    """The words of a file a hand-off names, while it sits inside the project
    and reads as text. None otherwise, and for a .env file, since it holds
    secrets: blurb.py refuses one alike."""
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


def wave_items(nn: str) -> list:
    """Every item of session NN's waves, newest wave first."""
    import waves
    out = []
    for _, path in reversed(waves.waves(nn)):
        try:
            with open(path) as f:
                out += waves.parse(f.read())[1]
        except OSError:
            continue
    return out


def wave_item(nn: str, n: str, title: str) -> dict:
    """Item n of session NN's waves under the title chat wrote, newest wave
    first, or {}. A number alone is not enough: a say-back's own items
    number from 1 too."""
    same = lambda s: " ".join(s.split()).casefold()
    return next((it for it in wave_items(nn) if it["n"] == n and same(it.get("title", "")) == same(title)), {})


def unfolded(found: list, own: str, seed: str) -> list:
    """Each item chat names by its title alone wears its case beneath it,
    folded shut: its question, decision, picture, Why and Wrong if, from its
    wave file. Chat writes the title once, as the pane shows it; a tap opens
    the rest. `seed` is the reply's mark, so the fold keeps one id per reply."""
    out = []
    for i, (kind, got) in enumerate(found):
        out.append((kind, got))
        m = kind == "label" and own and ITEM.match(got)
        after = found[i + 1] if i + 1 < len(found) else ("", "")
        if not m or after == ("label", "Question"):
            continue
        n, title = (s.strip() for s in got.split("·", 1))
        it = wave_item(own, n, title)
        if not it:
            continue
        parts = [f"**Question**\n\n{it['question']}" if it.get("question") else "",
                 it.get("decision", ""), it.get("show", ""),
                 f"**Why**\n\n{it['why']}" if it.get("why") else "",
                 f"**Wrong if**\n\n{it['wrong']}" if it.get("wrong") else ""]
        out.append(("case", (f"{n}:{seed}", blocks("\n\n".join(p for p in parts if p)))))
    return out


def reply(text: str, own: str = "") -> str:
    """Its last words, as a card. "Your move" and what follows is boxed.
    Its Copy takes the words whole, as the session wrote them. `own` is
    block()'s. An item named by its title alone folds its case from its wave."""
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
    at = next((i for i, (k, t) in enumerate(found) if (k, t) == ("label", "Your move")), -1)
    body = "".join(block(*b, own=own) for b in (found if at < 0 else found[:at]))
    move = "" if at < 0 else ('<div class="move"><div class="lab">Your move</div>'
                              + "".join(block(*b, own=own) for b in found[at + 1:]) + "</div>")
    # Its type, a chip: yellow when it asks for me, grey for a wait (page rule 48).
    # A hidden ": " follows it, so the text a voice reads or a copy takes is "Ruling: …".
    move = MOVE_TYPE.sub(lambda m: f'{m.group(1)}<span class="chip {m.group(2).lower()}">{m.group(2)}</span>'
                         '<span class="gap">: </span>', move, 1)
    whole = f'<div class="whole"><div class="txt" hidden>{esc(text)}</div>{page.CP}</div>'
    return f'<div class="reply">{whole}{body}{move}</div>'


def sign(how: str, to: str, words: str) -> str:
    """A hand-off's key: the page names a hand-off by it, and the server finds it again."""
    return hashlib.sha1(f"{how}\n{to}\n{words}".encode()).hexdigest()[:12]


def handoffs(found: list) -> list:
    """Every hand-off among blocks, as (how, session, words), inside lists
    and quotes too. A copy block under "Send to session 12." types, as a
    command does."""
    out = []
    for kind, got in found:
        if kind == "paste":
            out.append(("type", *got))
        elif kind == "hand":
            out.append(got)
        elif kind == "quote":
            out += handoffs(got)
        elif kind in ("ul", "ol"):
            for b in got[1] if kind == "ol" else got:
                out += handoffs(b)
    return out


def aimed(nn: str, key: str) -> tuple:
    """A hand-off, found again by its key in session NN's transcript, newest
    first, as (how, session, words). The words come from the transcript,
    never from the click, so a click types only what the session wrote."""
    path = located(nn, look=True)
    th = transcripts.thread(path) if path else None
    for t in reversed(th.turns if th else []):
        if t["who"] == "session":
            said = "\n\n".join(s["t"] for s in t["steps"] if s["k"] == "text")
            got = next((h for h in handoffs(blocks(said, False)) if sign(*h) == key), None)
            if got:
                return got
    return "", "", ""


def hand(nn: str, form: dict) -> str:
    """A hand-off's button, pressed in session NN's transcript.

    Type and Send work as the stage page's pair: Type leaves the words in
    the pane of the session they are for, this one's when none is named,
    no Return; Send types them and presses Return, or Return alone right
    after its own Type. Working, that session reads them once it can. Send
    answers is the clarify page's own take_all, on the named session's
    wave. A pane gone, Claude gone or a dialog waiting there refuses, in one
    sentence, and nothing is typed."""
    get = lambda k: (form.get(k) or [""])[0]
    how, to, words = aimed(nn, get("key"))
    if how == "answers":
        return clarify.take_all(to)
    if how != "type":
        return "That hand-off is no longer in the transcript. Reload the page."
    to = to or nn
    why, _, pane = page.typable(to, ("idle", "shell", "busy"))
    if why:
        return why
    send = get("send") == "yes"
    text = "" if send and get("only") == "return" else words
    return serve.Typing(lambda: "" if panes.say(pane, text, enter=send) else page.gone(to))


# ---- the turns --------------------------------------------------------------------

# A command I typed, or one a page typed for me, reads as a command.
COMMAND = re.compile(r"^(/[\w:-]+)(?=\s|$)\s*([\s\S]*)$")


def tag_of(nn: str) -> str:
    """The session as its turns name it: 81-C1, its number alone once it ended."""
    held = registry.entries()
    return plans.label(nn, plans.owners(held)) if nn in held else nn


def worked(seconds: float) -> str:
    s = round(seconds)
    if s < 60:
        return f"{s} s"
    m = round(s / 60)
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60} min"


def thumb(nn: str, at: int, k: int, w: int, h: int) -> str:
    """A picture, its box held at its size before it loads. A tap opens it."""
    src = f"{serve.address('transcript', nn)}/pic/{at}/{k}"
    size = f' width="{w}" height="{h}"' if w and h else ""
    return (f'<button class="b0 pic" data-src="{src}" aria-label="Picture {k + 1}">'
            f'<img src="{src}"{size} alt="" loading="lazy"></button>')


def number(n: int) -> str:
    return f'<span class="n">#{n}</span>' if n else ""


def mark(html: str) -> str:
    """A piece's mark: a hash of what it draws, worn as its data-h."""
    return hashlib.sha1(html.encode()).hexdigest()[:8]


def yours(i: int, n: int, t: dict, nn: str) -> str:
    text = re.sub(r"\[Image #\d+\]\s*", "", t["text"]).strip()
    cmd = COMMAND.match(text)
    said = (f'<div class="said"><code class="cmd">{esc(text)}</code></div>' if t.get("shell")
            else f'<div class="said"><code class="cmd">{esc(cmd.group(1))}</code>'
            f'{" " + esc(cmd.group(2)) if cmd.group(2) else ""}</div>' if cmd
            else f'<div class="said">{esc(text)}</div>' if text else "")
    pics = "".join(thumb(nn, *p) for p in t["pics"])
    # What one of Claude Code's own commands answered, beneath it.
    out = f'<div class="out"><pre>{esc(cut(t["out"]))}</pre></div>' if t.get("out") else ""
    who = f"Session {t['from']} · report" if t["from"] else "You"
    # Mine alone are the lines the up arrow brings back.
    cls = f'turn you{"" if t["from"] else " mine"}'
    inner = (f'<header><b class="by">{esc(who)}</b><span class="at">{esc(t["at"])}</span>{number(n)}</header>'
             f'{said}{out}' + (f'<div class="pics">{pics}</div>' if pics else ""))
    return f'<section class="{cls}" data-i="{i}" data-h="{mark(cls + inner)}">{inner}</section>'


def row(s: dict) -> str:
    """One step as one line, and the detail it unfolds to. A file's and a
    call's detail is read from disk once opened; a skill's is its words."""
    bad = '<span class="bad">failed</span>' if s["err"] else ""
    uid = esc(s["id"])
    if s["k"] == "skill":
        rest = f'<span class="rest">{esc(s["args"])}</span>' if s["args"] else ""
        detail = (f'<div class="detail" data-got="1" hidden><div class="k">Its words</div>'
                  f'<pre>{esc(s["args"])}</pre></div>' if s["args"] else "")
        return (f'<button class="b0 row did" data-id="{uid}" aria-expanded="false">{page.icon("command", 15)}'
                f'<span class="what">Ran /{esc(s["name"])}</span>{rest}</button>{detail}')
    if s["k"] == "file":
        cut = s["path"].rfind("/")
        tail = f'{s["add"]} lines' if s["verb"] == "wrote" else f'+{s["add"]} −{s["del"]}'
        return (f'<button class="b0 row did" data-id="{uid}" aria-expanded="false" title="{esc(s["path"])}">'
                f'{page.icon(s["verb"], 15)}<span class="what">{"Wrote" if s["verb"] == "wrote" else "Edited"} '
                f'{esc(s["path"][cut + 1:])}</span><span class="rest">{esc(s["path"][:max(cut, 0)])}</span>'
                f'<span class="tail">{tail}</span>{bad}</button><div class="detail" hidden></div>')
    return (f'<button class="b0 row call" data-id="{uid}" aria-expanded="false">{page.icon(s["tool"], 15)}'
            f'<span class="rest">{esc(s["say"])}</span>{bad}</button><div class="detail" hidden></div>')


# How a call sent to the background ended, as its notice says it.
ENDS = {"completed": "Done", "failed": "Failed", "killed": "Stopped"}
# The harness's words for a command that printed nothing.
QUIET = "(Bash completed with no output)"


def came_back(s: dict) -> str:
    """What a command or an agent gave back, under its line: running, how a
    call sent to the background ended, else what came back's first lines."""
    if s["out"] < 0 or (s["bg"] and not s["done"]):
        return '<div class="peek run"><i></i>Running…</div>'
    if s["bg"]:
        end = ENDS.get(s["done"], s["done"].capitalize())
        if s["tool"] == "agent" and s.get("used"):
            end += f' · {s["used"]} step{"s" if s["used"] != 1 else ""} · {worked(s.get("took", 0))}'
        return f'<div class="peek{" bad" if s["done"] in ("failed", "killed") else ""}">{esc(end)}</div>'
    lines, more = s["peek"] or ([], 0)
    if not lines or lines == [QUIET]:
        return '<div class="peek">No output</div>'
    rest = f'<span class="more">+{more} line{"s" if more != 1 else ""}</span>' if more else ""
    return f'<div class="peek"><pre>{esc(chr(10).join(lines))}</pre>{rest}</div>'


def ran(s: dict) -> str:
    """The model and effort an agent ran on, at its row's end, as
    lib/transcripts.py's ran_on() reads them: Sonnet 5.5 · medium. A model
    its call names by family alone reads as that family: Sonnet."""
    model, effort = (s or {}).get("ran") or ("", "")
    if not model:
        return ""
    said = models.name(model)
    said = said.capitalize() if said == model and model.isalpha() else said
    return f'<span class="tail">{esc(" · ".join(x for x in (said, effort) if x))}</span>'


def loud(s: dict) -> str:
    """A command or an agent: a line of its own, its kind named, and what
    came back beneath it. An agent's ends with its model and effort. A tap
    unfolds the whole of what went in and out."""
    bad = '<span class="bad">failed</span>' if s["err"] else ""
    return (f'<button class="b0 row call loud {s["tool"]}" data-id="{esc(s["id"])}" aria-expanded="false">'
            f'{page.icon(s["tool"], 15)}<span class="what">{"Command" if s["tool"] == "command" else "Agent"}</span>'
            f'<span class="rest">{esc(s["say"])}</span>{ran(s)}{bad}</button><div class="detail" hidden></div>'
            f'{came_back(s)}')


def fold(run: list) -> str:
    """A run of finished calls as one line: how many, and of what, in words (rule 8)."""
    kinds: dict = {}
    for s in run:
        kinds[s["tool"]] = kinds.get(s["tool"], 0) + 1
    words = " · ".join(f"{n} {WORDS[k][0 if n == 1 else 1]}" for k, n in kinds.items())
    return (f'<button class="b0 row fold" data-id="f:{esc(run[0]["id"])}" aria-expanded="false">'
            f'{page.icon("right", 15, "i shut")}{page.icon("down", 15, "i open")}<span class="what">{len(run)} steps</span>'
            f'<span class="rest">{words}</span></button>'
            f'<div class="sub" hidden>{"".join(row(s) for s in run)}</div>')


# What a wake from an agent says happened. Any other says how its call ended.
WOKE = {"report": "Report", "message": "Message", "waiting": "Still working"}


def woke(s: dict) -> str:
    """A wake: a line across the turn, its time and what woke it, then what
    happened, an agent's ending with its model and effort. One that brought
    words unfolds to them, read from disk only then."""
    call = s["call"] or {}
    tool = call.get("tool") or ("agent" if s["how"] in WOKE else "other")
    word = WOKE.get(s["how"]) or ENDS.get(call.get("done", ""), "Ended")
    used = call.get("used", 0)
    tail = f'{used} step{"s" if used != 1 else ""} · {worked(call.get("took", 0))}' if tool == "agent" and used else ""
    line = f'<div class="wake"><b>{esc(s["at"])}</b><span>{esc(call.get("say") or s["name"] or "A task")}</span></div>'
    what = f'{page.icon(tool, 15)}<span class="what">{word}</span><span class="rest">{esc(tail)}</span>{ran(call)}'
    if not s["has"]:
        return line + f'<div class="row wk {tool}">{what}</div>'
    return (line + f'<button class="b0 row wk {tool}" data-id="{esc(s["id"])}" aria-expanded="false">{what}'
            f'{page.icon("right", 15, "i shut")}{page.icon("down", 15, "i open")}</button>'
            '<div class="detail" hidden></div>')


def stretch(steps: list, own: str = "") -> list:
    """The session's work from a wake to the next, in order: its notes and
    acts, then its reply, the words after its last act. `own` is the
    session's number, block()'s."""
    last = max((k for k, s in enumerate(steps) if s["k"] != "text"), default=-1)
    out, run = [], []
    for s in steps[:last + 1] + [None]:
        if s is not None and s["k"] == "call" and s["tool"] not in transcripts.LOUD:
            run.append(s)
            continue
        if run:
            out.append(row(run[0]) if len(run) == 1 else fold(run))
            run = []
        if s is None:
            break
        if s["k"] == "text":
            out += [f'<div class="nt">{inline(t) if k == "p" else block(k, t, own=own)}</div>'
                    for k, t in blocks(s["t"], False)]
        elif s["k"] == "call":
            out.append(loud(s))
        elif s["k"] == "arrived":
            out.append(woke(s))
        else:
            out.append(row(s))
    words = [s["t"] for s in steps[last + 1:]]
    if words:
        out.append(reply("\n\n".join(words), own))
    return out


def theirs(i: int, n: int, t: dict, tag: str, own: str = "") -> str:
    """The session's turn, each piece of its thread wearing its mark. `own`
    is the session's number, block()'s."""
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


def turned(nn: str, th) -> str:
    """Every turn, numbered as the copy numbers it. A prompt I took back is
    skipped, as the pane no longer shows it."""
    tag, idle = tag_of(nn), status(nn) == "idle"
    return "".join(yours(i, n, t, nn) if t["who"] == "you" else theirs(i, n, t, tag, nn)
                   for i, t, n in th.numbered(idle))


def queued(th) -> str:
    """My lines typed while it worked, at the foot, until it reads them."""
    return '<div id="queued">' + "".join(
        f'<section class="turn you queued"><header><b class="by">You</b>'
        f'<span class="at">Queued · it reads this when its turn ends</span></header>'
        f'<div class="said">{esc(s)}</div></section>' for s in th.waiting()) + "</div>"


def running(th, nn: str, now: str) -> str:
    """Everything still running, counted and named, at the transcript's
    foot: each agent, command, browser script and wait it sent to the
    background, whatever its state. A server never shows. An agent it
    waits on inside its turn shows only while it works."""
    mine = registry.entries().get(nn) or {}
    rec = registry.claude_records().get(mine.get("session_id")) if mine else None
    steps = th.running(wake.started(rec)) if th and rec else []
    steps += [s for s in th.calls.values() if s["k"] == "call" and s["tool"] == "agent"
              and s["out"] < 0] if th and now == "working" else []
    if not steps:
        return '<div id="running"></div>'
    return (f'<div id="running"><div class="running"><div class="rh"><i></i>{len(steps)} running</div>'
            + "".join(f'<div class="rn">{page.icon(s["tool"], 14)}<span>{esc(s["say"])}</span></div>'
                      for s in steps)
            + "</div></div>")


def state(nn: str) -> str:
    """The session's state, as the rail reads it: working, idle, waiting,
    closed or gone. It colours the newest turn's edge, and shows nowhere
    else: the rail and the tab already wear it."""
    mine = registry.entries().get(nn)
    rec = registry.claude_records().get(mine.get("session_id")) if mine else None
    return page.shown(nn, mine, rec)[1] if mine else "gone"


# ---- the page, and what it asks for -------------------------------------------------

# Claude Code's own commands that need no picker, after my skills in the /
# menu, each in its docs' words.
COMMANDS = [("clear", "Start a new conversation with empty context."),
            ("compact", "Free up context by summarizing the conversation so far."),
            ("context", "Visualize current context usage as a colored grid.")]


def meter(nn: str) -> str:
    """What its status line last printed, atop the Info panel, whole. Nothing
    kept yet, nothing shows."""
    try:
        with open(os.path.join(registry.folder(nn), registry.STATUSLINE)) as f:
            lines = [transcripts.ANSI.sub("", line).strip() for line in f.read().splitlines()]
    except OSError:
        lines = []
    return '<div class="meter" id="meter">' + "".join(f"<div>{esc(line)}</div>" for line in lines if line) + "</div>"


def cut(text: str) -> str:
    return text if len(text) <= SHOWN else text[:SHOWN] + "\n…"


def detail(nn: str, uid: str) -> str:
    """What one call was handed and what came back, or a file's change."""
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
    # An agent sent to the background hands back only Claude Code's own note
    # here. Its report arrives later, at its wake.
    if step.get("tool") == "agent" and step.get("bg"):
        return part("What went in", sent)
    pics = [(step["out"], k, *transcripts.dimensions(s))
            for k, s in enumerate(transcripts.images(transcripts.record(path, step["out"])))] if step["pics"] else []
    said = back if back else "A picture." if pics else "Still running." if back is None else "Nothing."
    # A call still running is never kept: data-live. transcript.js reads it
    # again, while unfolded, each time 1100 draws the page.
    live = '<i data-live hidden></i>' if back is None and not pics else ""
    return ((part("What went in", sent) if sent else "") + part("What came back", said) + live
            + (f'<div class="pics small">{"".join(thumb(nn, *p) for p in pics)}</div>' if pics else ""))


def picture(nn: str, at: str, k: str):
    """One picture a record carries, as its bytes and their type."""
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
    """The reply Claude Code suggests: faint text alone on its prompt, the
    lines between the rule above it and the one beneath. Words typed there,
    in the pane, mean none."""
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
    """A dialog waiting at the screen's foot: its words, line by line, its
    choices as [number, label, note], and its foot. Nothing, unless its
    foot says how to close it."""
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
    """The session's mode, as its pane's foot names it, "mode" dropped:
    auto, manual, plan, accept edits. Hidden under a dialog: nothing."""
    found = [m.group(1) for runs in lines if (m := MODE.search(text_of(runs)))]
    return found[-1].removesuffix(" mode") if found else ""


# A session waiting with no choices to read: a panel, as /usage opens. Close
# is Escape there.
PANEL = ('<div class="ask"><div class="q">A panel waits in its pane.</div>'
         '<button class="b0 ch shut"><span>Close</span></button></div>')


def offer(nn: str):
    """What only the pane shows: its mode, in the Info panel, and above the box a
    dialog waiting, else the reply Claude Code suggests once a turn ends.
    The pane's screen is read off 1100's queue, serve.Typing's, so no page
    waits on iTerm."""
    now = status(nn)
    pane = pane_of(nn) if now in ("idle", "shell", "busy", "waiting") else ""
    return serve.Typing(lambda: offered(now, iterm.screen(pane) if pane else []))


def offered(now: str, lines: list) -> str:
    """offer()'s answer, from the session's status and its pane's screen."""
    words, choices, _ = ask(lines) if now == "waiting" else ([], [], "")
    tip = hint(lines) if now == "idle" and not choices else ""
    shown = [c for c in choices if c[1] != FREE]
    # Its words above its question scroll on their own, a file's preview
    # among them, so the question and its choices always show.
    above = ('<div class="ask">' + (f'<div class="ctx">{esc(chr(10).join(words[:-1]))}</div>' if words[1:] else "")
             + f'<div class="q">{esc(words[-1] if words else "")}</div>'
             + "".join(f'<button class="b0 ch" data-n="{n}"><b>{n}</b><span>{esc(label)}'
                       + (f"<small>{esc(note)}</small>" if note and note != label else "")
                       + "</span></button>" for n, label, note in shown) + "</div>" if shown
             else f'<button class="b0 hint" data-text="{esc(tip)}"><span>{esc(tip)}</span><kbd>Tab</kbd></button>'
             if tip else PANEL if now == "waiting" else "")
    at = mode(lines)
    return (f'<div id="offer">{above}</div>'
            + (f'<button class="b0 mode" id="mode" title="Shift+Tab: its next mode">{esc(at)}</button>' if at else ""))


def amend(nn: str, pane: str, line: str) -> str:
    """My own words into a waiting dialog's own field: its "Type something."
    picked, else its last choice, No, with Tab, then the words and Return."""
    _, choices, foot = ask(screen(nn))
    free = next((n for n, label, _ in choices if label == FREE), "")
    if free:
        done = panes.say(pane, free, enter=False) and panes.say(pane, line)
    elif AMEND in foot and choices and choices[-1][1].startswith("No"):
        done = panes.press(pane, *["down"] * (len(choices) - 1), "tab") and panes.say(pane, line)
    else:
        return "This dialog takes no words. Tap one of its choices."
    return "" if done else page.gone(nn)


# ---- the box I type into ---------------------------------------------------------------

def keep(nn: str, name: str, data: str) -> str:
    """A file from the paperclip, kept in the session's own folder, under
    sent/. A name already there takes a number. Its path, whole."""
    folder = os.path.join(registry.folder(nn), "sent")
    os.makedirs(folder, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", os.path.basename(name)).strip("-.") or "file"
    stem, ext = os.path.splitext(safe)
    path, i = os.path.join(folder, safe), 2
    while os.path.exists(path):
        path, i = os.path.join(folder, f"{stem}-{i}{ext}"), i + 1
    with open(path, "wb") as f:
        f.write(base64.b64decode(data))
    return path


def take(nn: str, form: dict) -> str:
    """Send, pressed: my words, then each file's path, typed into the
    session's pane, then Return. Working, it reads the line once its turn
    ends. Whatever would type into the wrong place is refused, in one
    sentence, and nothing is typed. Stop, pressed, is Escape in the pane;
    a choice, pressed, its number; the mode, pressed, Shift+Tab; Close, on
    a panel, Escape; a hand-off's button, hand(); a press on the advisor's
    panel, advisor-page.py's take(). Each types off 1100's draw queue,
    serve.Typing's; the checks, and a file kept, come first, on it."""
    get = lambda k: (form.get(k) or [""])[0]
    if get("act") == "hand":
        return hand(nn, form)
    if get("act") == "advise":
        return advisor.take(nn, form)
    if get("act") == "stop":
        return stop(nn)
    if get("act") == "answer":
        return answered(nn, get("n"))
    if get("act") == "mode":
        return moved(nn)
    if get("act") == "close":
        return shut(nn)
    if get("act") != "send":
        return f"This page takes no {get('act') or 'unnamed'} press. Nothing was typed."
    text, files = get("text").strip(), list(zip(form.get("name", []), form.get("data", [])))
    if not text and not files:
        return "There were no words or files to send. Nothing was typed."
    # A dialog waiting takes my words into its own field. A sender that
    # cannot see it, as my app chat, says plain=yes, and is refused instead.
    asked = status(nn) == "waiting"
    if asked and get("plain") == "yes":
        return f"Session {nn} has a question open; answer it first."
    why, _, pane = page.typable(nn, ("waiting",) if asked else ("idle", "shell", "busy"))
    if why:
        return why
    try:
        paths = [keep(nn, name, data) for name, data in files]
    except (OSError, ValueError):
        return "A file could not be kept. Nothing was typed."
    line = " ".join([text] + paths if text else paths)
    if asked:
        return serve.Typing(lambda: amend(nn, pane, line))
    return serve.Typing(lambda: "" if panes.say(pane, line) else page.gone(nn))


def stop(nn: str) -> str:
    """Escape, pressed in the pane of a session at work: its turn stops.
    Its turn already over, nothing is pressed."""
    if status(nn) != "busy":
        return f"Session {nn} is not working. Nothing was stopped."
    why, _, pane = page.typable(nn, ("busy",))
    if why:
        return why
    return serve.Typing(lambda: "" if panes.press(pane, "escape") else page.gone(nn))


def moved(nn: str) -> str:
    """Shift+Tab, pressed in the pane: the session's next mode. Never while
    a dialog waits, where Shift+Tab answers it."""
    why, _, pane = page.typable(nn, ("idle", "shell", "busy"))
    if why:
        return why
    return serve.Typing(lambda: "" if panes.press(pane, "shift-tab") else page.gone(nn))


def shut(nn: str) -> str:
    """Escape, pressed in the pane while a panel waits there: it closes."""
    if status(nn) != "waiting":
        return f"Nothing waits in session {nn}. Nothing was pressed."
    why, _, pane = page.typable(nn, ("waiting",))
    if why:
        return why
    return serve.Typing(lambda: "" if panes.press(pane, "escape") else page.gone(nn))


def answered(nn: str, n: str) -> str:
    """A dialog's choice, its number typed into the pane, as my keyboard
    would. Its dialog already closed, nothing is typed."""
    if not re.fullmatch(r"[1-9]", n):
        return f"{n or 'A blank'} is not a choice from 1 to 9. Nothing was typed."
    if status(nn) != "waiting":
        return f"No dialog waits in session {nn}. Nothing was typed."
    why, _, pane = page.typable(nn, ("waiting",))
    if why:
        return why
    return serve.Typing(lambda: "" if panes.say(pane, n, enter=False) else page.gone(nn))


BOX = """<div class="box" id="box"><div class="menu" id="menu" hidden></div><div id="offer"></div>
<div class="att" id="att" hidden></div><p class="why" id="why" hidden></p>
<div class="line"><textarea id="words" rows="1" placeholder="Type or dictate" aria-label="A line for session {nn}"></textarea>
<button class="b0 send" id="send" disabled>Send</button></div>
<input id="pick" type="file" multiple hidden></div>"""

# The Info tab at the top right, and its panel: the status line, the
# keep-warm line, four arrows, the mode and the paperclip.
INFO = """<div class="inf" id="inf"><button class="b0 itab" id="itab" aria-label="Info" title="Info" aria-expanded="false">{info}</button>
<div class="rows">{meter}<div id="warm">{warm}</div>
<div class="moves"><button class="b0" id="first" aria-label="First message" title="First message" disabled>{first}</button>
<button class="b0" id="prev" aria-label="Previous prompt" title="Previous prompt" disabled>{up}</button>
<button class="b0" id="next" aria-label="Next prompt" title="Next prompt" disabled>{down}</button>
<button class="b0" id="last" aria-label="Last message" title="Last message" disabled>{last}</button></div>
<button class="b0 item" id="mode" title="Shift+Tab: its next mode" hidden>{play}<span>Mode</span><b id="modev"></b></button>
<button class="b0 item" id="clip">{clip}<span>Attach a photo or a file</span></button></div></div>"""


def warmth(nn: str) -> str:
    """Session NN's keep-warm row: when its next line goes, why none goes,
    or, red, why its last one failed."""
    rec = registry.entries().get(nn)
    if not rec:
        return '<div class="warm"><span>Keep-warm</span><small>no session</small></div>'
    at, why, fail = warm.next_line(nn, rec)
    clock = lambda t: time.strftime("%H:%M", time.localtime(t))
    if fail:
        return (f'<div class="warm fail"><span>Keep-warm</span><small>{clock(fail["at"])} · {esc(fail["why"])}</small>'
                '<b>Failed</b></div>')
    if at:
        return f'<div class="warm"><span>Keep-warm</span><b>{clock(at)}</b></div>'
    return f'<div class="warm"><span>Keep-warm</span><small>none: {esc(why)}</small></div>'


# ---- the look: page.py's tokens, then the transcript's own -----------------------------

STYLE = "<style>\n" + page.shared("transcript.css") + "</style>\n"
# A chart wears the clarify page's look: the shell's #items rules for a
# chart and its legend, on this page's .tx.
CHART_LOOK = page.whole(page.shared("shell.css"), r"#items \.(chart|legend|lg)\b").replace("#items", ".tx") + "\n"


# ---- the page on the contract --------------------------------------------------
#
# 1100 draws the whole page each time a file it names moves, and lib/live.py
# puts in place only what changed, so a turn growing lands piece by piece,
# and what I unfolded, highlighted, scrolled to and typed stays. The page's
# own script, .claude/pages/scripts/transcript.js, then only works the box, unfolds
# a call, reads what only the pane shows, and sends each press. The
# advisor's panel rides inside: .claude/pages/scripts/advisor.js.

def drawn(nn: str) -> str:
    """Session NN's Transcript tab, whole: its turns drawn by 1100, the
    data its script reads in a JSON script."""
    path = located(nn, look=nn not in ENDED)
    th = transcripts.thread(path) if path else None
    empty = f"Session {nn} has no transcript." if not path else "Nothing said yet."
    now = state(nn)
    menu = [(name, re.split(r"(?<=\.)\s", said, maxsplit=1)[0]) for name, said, _ in skills_page.heads()] + COMMANDS
    steers = " data-steers" if page.into(nn) == "btn ask" else ""
    adv = advisor.seat(nn)
    mine = (registry.entries().get(nn) or {}).get("session_id", "")
    data = json.dumps({"base": serve.address("transcript", nn), "skills": menu,
                       "icons": {"file": page.icon("read", 18), "x": page.icon("close", 16)}}).replace("</", "<\\/")
    # Its scripts load before anything they draw on: the box never paints
    # while one is still on the way, so it takes the cursor before it
    # first paints.
    body = (live.watch(mine)
            + f'<script src="{live.src("transcript.js")}"></script>\n<script src="{live.src("advisor.js")}"></script>\n'
            + page.ZOOM + f'<script src="{live.src("charts.js")}"></script>\n'
            + STYLE + CHART_LOOK
            + f'<div class="tx" id="tx" data-state="{esc(now)}" data-claude="{esc(status(nn))}"'
            f' data-t="{esc(os.path.basename(path))}"{steers}>'
            + '<div class="ip">'
            + INFO.format(info=page.icon("info", 16), meter=meter(nn), warm=warmth(nn), first=page.icon("first", 20),
                          up=page.icon("up", 20), down=page.icon("down", 20), last=page.icon("last", 20),
                          clip=page.icon("clip", 16), play=page.icon("play", 16))
            + (f'<div class="tp">{live.part("The panel", advisor.drawn, nn)}' if adv else "")
            + '<div class="scroll" id="scroll">'
            + f'<div id="turns">{live.part("The turns", turned, nn, th) if th else ""}</div>' + running(th, nn, now)
            + (queued(th) if th else '<div id="queued"></div>') + f'{page.blank(empty)}</div>'
            + ("</div>" if adv else "") + "</div>"
            + BOX.format(nn=nn) + "</div>"
            + f'<div class="viewer" id="viewer" hidden><img alt=""><button class="b0 shut" aria-label="Close">'
            f'{page.icon("close", 20)}</button></div>' + page.ANYWHERE + page.COPY
            + f'<script type="application/json" id="tdata">{data}</script>\n')
    return page.render(f"{nn}-transcript", [("", body)], refresh=0)


def files(nn: str) -> list:
    """Every file whose write can move session NN's tab: its transcript,
    its folder while it has none yet, every session's record, waves and
    plan, Claude Code's records, its status line, the keep-warm folder,
    where a failed line is kept, every skill's head, the advisor's
    panel's own, and each agent's own while what it ran on is not known."""
    held = registry.entries()
    path = located(nn)
    out = registry.watched(list(held))
    if path:
        out += [path] if os.path.exists(path) else [os.path.dirname(path)]
        out += transcripts.awaited(path, transcripts.thread(path)) if os.path.exists(path) else []
    out.append(os.path.join(registry.folder(nn), registry.STATUSLINE))
    out.append(warm.STATE)
    out += [os.path.join(registry.folder(n), plans.PLAN) for n in held]
    out += [skills_page.SKILLS] + [os.path.join(skills_page.SKILLS, s, "SKILL.md")
                                   for s in registry.listing(skills_page.SKILLS)]
    return out + (advisor.files(nn) if advisor.seat(nn) else [])


def panes_open():
    """Every open pane, as 1100 last read iTerm: a pane closing moves the
    newest turn's edge, and no file carries it."""
    found = panes.LAST[1]
    return None if found is None else sorted(found)


# The page's contract, lib/live.py's: its address, its draw, its files, its look, its take.
LIVE = live.Page(serve.address("transcript", r"(\d{2})"), drawn, files=files, looks=[panes_open], take=take)
