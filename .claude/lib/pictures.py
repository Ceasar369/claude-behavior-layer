"""pictures.py — a folder tree and a table, drawn one way on every tab: Transcript, Clarify and Explanation.

A tree marks each changed line after its name, two spaces past it:
`└── warm.py   ~ no time limit`. Its whole line wears the change's colour,
green added, gold changed, red removed, its note plain and grey. A line
opening with its mark, as `+ a new line`, wears it the same way. A fence
with no tree glyph, or no mark, is no tree, and stays plain text.

A table takes TABLE, its class: the reading size, spanning its width.
Both looks live in .claude/pages/styles/shell.css, which every page loads.
A table is a heading line, then dashes between pipes, |---|---|, then
its rows: tables() finds each in a field's lines, and table() draws one,
its first row the heading, a `code span` kept as code. steps() says
whether one lists steps in order, its first heading Step or Steps,
which a chart shows instead.

Imported, never run.
"""

import html
import re

# A mark after a name, then its note; or a mark opening the line.
AFTER = re.compile(r"^(.*?\S)\s{2,}([+~-])(?:\s+(.*))?$")
BEFORE = re.compile(r"^(\s*)([+~-])\s(.*)$")
KIND = {"+": "add", "~": "chg", "-": "del"}
TABLE = "pic-table"


# A folder tree's own glyphs: a fence without them is no tree.
GLYPHS = re.compile(r"[├└│]|/\s*$", re.M)


def tree(text: str) -> str:
    """The tree, drawn, or "" when no line carries a mark, or the fence is no tree."""
    if not GLYPHS.search(text):
        return ""
    rows, marked = [], False
    for line in text.split("\n"):
        m, b = AFTER.match(line), BEFORE.match(line)
        if m:
            marked = True
            note = f'<span class="why">{html.escape(m.group(3))}</span>' if m.group(3) else ""
            rows.append(f'<div class="{KIND[m.group(2)]}">{html.escape(m.group(1))}{note}</div>')
        elif b:
            marked = True
            rows.append(f'<div class="{KIND[b.group(2)]}">{html.escape(line)}</div>')
        else:
            rows.append(f"<div>{html.escape(line) or ' '}</div>")
    return f'<pre class="pic-tree">{"".join(rows)}</pre>' if marked else ""


# A table's second line: dashes between pipes, as |---|:--:|.
RULE = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
# A code span in a cell.
CODE = re.compile(r"`([^`]+)`")
# A table of steps: its first heading reads Step or Steps, bold or not.
STEP = re.compile(r"^\W*steps?\W*$", re.I)


def cells(line: str) -> list:
    """One table row's cells, its outer pipes dropped."""
    row = line.strip()
    return [c.strip() for c in row[row.startswith("|"):len(row) - row.endswith("|")].split("|")]


def tables(lines: list) -> list:
    """Each table in `lines`, in order, as (first, end, rows): its first
    line's index, the index past its last, and its rows of cells, the
    heading first. Its rows run until a line holding no pipe."""
    out, i = [], 0
    while i + 1 < len(lines):
        if "|" in lines[i] and "|" in lines[i + 1] and RULE.match(lines[i + 1]):
            rows, j = [cells(lines[i])], i + 2
            while j < len(lines) and "|" in lines[j] and lines[j].strip():
                rows.append(cells(lines[j]))
                j += 1
            out.append((i, j, rows))
            i = j
        else:
            i += 1
    return out


def steps(rows: list) -> bool:
    """Whether a table lists steps in order: its first heading reads Step
    or Steps. A list numbered 1, 2, 3 under any other heading is no steps."""
    return bool(rows and rows[0] and STEP.match(rows[0][0]))


def table(rows: list, words=html.escape) -> str:
    """One table, drawn: its first row the heading, a cell's text wrapping,
    a `code span` kept as code. `words` draws the text around each span;
    the page passes its own, which links what it names."""
    def cell(text: str, tag: str) -> str:
        parts = CODE.split(text)
        inner = "".join(f"<code>{html.escape(p)}</code>" if k % 2 else words(p) for k, p in enumerate(parts))
        return f"<{tag}>{inner}</{tag}>"
    row = lambda r, tag: "<tr>" + "".join(cell(c, tag) for c in r) + "</tr>"
    return (f'<div class="nt"><div class="grid"><table class="{TABLE}"><thead>{row(rows[0], "th")}</thead>'
            f'<tbody>{"".join(row(r, "td") for r in rows[1:])}</tbody></table></div></div>')
