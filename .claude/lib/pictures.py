"""pictures.py — a folder tree and a table, drawn one way on every tab: Transcript, Clarify and Explanation."""
# A tree marks each changed line after its name, two spaces past it: `└── warm.py   ~ no time limit`.
# The whole line wears the change's colour (green added, gold changed, red removed), its note plain and grey.
# A fence with no tree glyph, or no mark, is no tree and stays plain text.
# Both looks live in .claude/pages/styles/shell.css, which every page loads; a table takes TABLE, its class.
# A table is a heading line, dashes between pipes, then rows.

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
    """Each table in `lines`, as (first, end, rows): its first index, the index past its last, its cell rows."""
    # Its rows run until a line holding no pipe.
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
    """Whether a table lists steps in order: its first heading reads Step or Steps, which a chart shows instead."""
    return bool(rows and rows[0] and STEP.match(rows[0][0]))


def compares(rows: list) -> bool:
    """Whether a table lays what is proposed beside something else: a Proposed or a proposes column, and two more."""
    heads = [re.sub(r"\W", "", c).lower() for c in rows[0]] if rows else []
    return len(heads) >= 3 and any(h == "proposed" or h.endswith("proposes") for h in heads[1:])


# A proposal cell ends on the column it sits closest to, in braces: `{Today}`, or `{Today, My co-founder}` for
# a tie, or `{New}`. Braces naming no column stay words.
NEAR = re.compile(r"\s*\{([^{}]+)\}\s*$")
# Each compared column's colour, the explanation page's chart colours; a peer named alone takes Peers'.
COLOUR = {"Today": "#60a5fa", "Peers": "#22d3ee", "My co-founder": "#a78bfa", "Instead": "#fb923c", "New": "#facc15"}


def closest(rows: list) -> tuple:
    """The rows, each closest-column mark taken off, and each cell's look: (its colour, its chips' html)."""
    # A heading's look is its dot; an underlined cell's, its colour alone; a proposal cell's, its chips alone.
    heads = {h.lower(): h for h in rows[0][1:]} if rows else {}
    colour = lambda h: COLOUR.get(h, COLOUR["Peers"])
    plain, looks, named = [list(r) for r in rows], [[("", "")] * len(r) for r in rows], set()
    for r, row in enumerate(rows[1:], 1):
        for c, text in enumerate(row):
            m = NEAR.search(text)
            near = [heads.get(n.strip().lower(), "New" if n.strip().lower() == "new" else "")
                    for n in m.group(1).split(",")] if m else []
            if not near or "" in near:
                continue
            plain[r][c] = text[:m.start()]
            word = lambda h: ("Near Today" if len(near) > 1 else "Same as Today") if h == "Today" else (
                "New" if h == "New" else f"Near {h}")
            looks[r][c] = ("", "".join(f'<span class="cc-chip" style="--cc:{colour(h)}">{html.escape(word(h))}</span>'
                                       for h in near))
            for h in near:
                named.add(h)
                if h != "New":
                    k = list(rows[0]).index(h)
                    looks[r][k] = (colour(h), looks[r][k][1])
    if rows:
        looks[0] = [(colour(h), "") if c and (h in COLOUR or h in named) else ("", "") for c, h in enumerate(rows[0])]
    return plain, looks


def dressed(inner: str, look: tuple, head: bool = False) -> str:
    """One cell's drawn words, with its closest-column look: a heading's dot, an underline, or chips under it."""
    tint, chips = look
    if tint and head:
        return f'<span class="cc-dot" style="--cc:{tint}"></span>{inner}'
    if tint:
        inner = f'<span class="cc-near" style="--cc:{tint}">{inner}</span>'
    return inner + (f'<span class="cc-chips">{chips}</span>' if chips else "")


def table(rows: list, words=html.escape) -> str:
    """One table, drawn: its first row the heading, a `code span` kept as code, each closest-column mark drawn."""
    # `words` draws the text around each span; the page passes its own, which links what it names.
    rows, looks = closest(rows)

    def cell(text: str, look: tuple, tag: str) -> str:
        parts = CODE.split(text)
        inner = "".join(f"<code>{html.escape(p)}</code>" if k % 2 else words(p) for k, p in enumerate(parts))
        return f"<{tag}>{dressed(inner, look, tag == 'th')}</{tag}>"
    row = lambda r, tag: "<tr>" + "".join(cell(c, look, tag) for c, look in zip(rows[r], looks[r])) + "</tr>"
    return (f'<div class="nt"><div class="grid"><table class="{TABLE}"><thead>{row(0, "th")}</thead>'
            f'<tbody>{"".join(row(r, "td") for r in range(1, len(rows)))}</tbody></table></div></div>')
