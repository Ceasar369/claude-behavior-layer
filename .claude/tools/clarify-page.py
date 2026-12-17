#!/usr/bin/env python3
"""clarify-page.py — the page 1100 draws for clarify-items, at /p/clarify/NN, and the wave file behind it."""

import argparse
import contextlib
import fcntl
import functools
import glob
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parents[1] / "lib"))
import checks
import ending
import follow
import items as items_read
import live
import pictures
import page
import panes
import plans
import ports
import registry
import sent as pics
import sentences
import serve
import successor
import transcripts
# The wave file's own reading and writing, lib/waves.py's. Each name stays
# this tool's too, for the files that read a wave through it.
from waves import GIVEN, NUMBERED, answered, dump, folder, newest, parse, typed, waves

USAGE = """Every item a wave shows is new, numbered in the order I read it, from one
count per session. A session never writes a wave file. It hands
this tool its items, and asks it for my answers.

  clarify-page.py wave    NN [--then "/clarify-items"]   the next wave, items on stdin
  clarify-page.py answers NN [--since K]                 my answers, then my side note or "none"
  clarify-page.py close   NN [--chat --why "…"|--answered]  the round, closed
  clarify-page.py row     NN                             a launch row for my advisor, one JSON line on stdin
  clarify-page.py propose NN --item N --agree|--feedback --by MM [--why "…"]
                                                         a session's opinion, under its item; --by Codex, an outside AI's
  clarify-page.py propose NN --note [--whole] --by MM [--why "…"]  a session's side note, on stdin
  clarify-page.py rule    NN --item N --agree|--feedback   my answer, given for me
  clarify-page.py rule    NN --note --take MM|--skip MM    session MM's proposed side note, ruled for me
  clarify-page.py send    NN                             Send, pressed for me
  clarify-page.py fix     NN --item N                    one unanswered item, replaced, on stdin

wave numbers each item and writes .claude/state/sessions/NN/waves/wave-N.md:
1100 shows it in the session's hub until it is sent. An item opens with
"## " and its title, which is the answer.
wave and fix refuse an item whose title, or any sentence, runs past ten
words, as hooks/turn-shape.py counts them, a Why past three facts or
naming none of my axes, a ruling item missing its why, its wrong or its
comparison table, and a table of steps: steps in order take a chart.
A ruling item may carry its phase1: what a person sees change in Phase 1.
A field's first line sits after its name, every further line indented two
spaces. No --then types /clarify-items on Send.

My answers go into the wave, as each item's agree and feedback lines, as I
type them. Send types the wave's then: line into the session's pane, once,
my side note after it. close --chat marks a wave answered or dropped in
chat as sent, and types nothing: it takes --answered, or its reason, --why,
which opens the next wave. A launch row for my advisor rides the wave's own
row: line, never my side note.

A fence in a field draws as itself: ```mermaid as a chart, a table as rows,
any other as text. The first line under a chart or a table is its title,
"Figure: …"; wave refuses a chart with none. How each is drawn:
.claude/skills/clarify-items/pictures.md.

A session that gives me its opinion puts each verdict under its item,
with propose. Its own transcript first shows each file the item's key
sources name read, whole or at the lines cited, or propose names each one
and places nothing: unread(). wave and fix refuse a key source no file
holds, and one past LONG lines naming no line. A feedback, and an agree
once I spoke in that session since the wave, then passes a fresh helper's
check, or propose writes its brief and places nothing: checked(). A
feedback's words come on stdin. On an item, they open
**Wrong**:, **Fix**: and **Source**:, in order, each at a line's start,
then **Peers**: when peers apply: unshaped(). An item holds one opinion
per session, eight at most: a session proposing again replaces its own.
propose --note adds its side note beside mine, and Send waits until I take
or skip it. A proposal holding a stopping word is refused, as
lib/ending.py reads it: only /9-stop ends its reader, and holding off is
"Stay idle."

rule and send are drive's, for each session it drives. clarify-items uses
rule too, to mark on the page what I answered in chat."""

# One refusal, switched: a proposal points nowhere outside itself.
REFUSALS_ON = True
# Words that point a proposal at something its reader never received.
POINTS = re.compile(r"\bsession \d+['’]s\b|\bas for\b|\bas above\b|\bsame as\b", re.I)
# The most words an item's title holds, as clarify-items sets. Its sentences
# are held past lib/sentences.py's SENTENCE_HOLD, as the turn's are.
SHORT = 9
# The most facts an item's Why lists under its reason.
FACTS = 3
# My five axes, one of which every Why names.
AXES = re.compile(r"\b(want|fast|slow|token|friendly|mistake)", re.I)
# The lines past which a cited file is long: its source names the line it rests on.
LONG = 2000
# An explaining item's kind: it shows me what exists, and my answer on it reads Understood.
EXPLAINING = "explaining"
# The one question a wave's last item always asks.
NEXT = "What do we explore next?"
KEY = "key:"
KEYS = 3

def fail(why: str) -> None:
    print(why, file=sys.stderr)
    sys.exit(1)

def reject_if(reason):
    if reason:
        fail(reason)

def require(ok, why):
    if not ok:
        fail(why)

def untitled(it: dict) -> bool:
    for k in GIVEN:
        field = iter(lines(it.get(k)))
        # Consume both ends before looking for the next nonempty line.
        while any(line.startswith("```") for line in field):
            if not any(line.startswith("```") for line in field) or not next(field, "").startswith("Figure:"):
                return True
    return False

def whole(it: dict) -> str:
    """An item's title as written: parse() split it at its first "·"."""
    return it["n"] if it["title"] == it["n"] else f"{it['n']} · {it['title']}"

def prose_sentences(lines):
    return (pair for line in lines for pair in sentences.sentences(line))

def unfit(it: dict, title: str) -> str:
    """Why an item cannot go on a wave, or "". Its words count as hooks/turn-shape.py counts a turn's."""
    kind, show = it.get("kind"), it.get("show") or ""
    if not it.get("question"):
        return f"'{title}' needs a question."
    next_item = it["question"].strip() == NEXT
    if kind and kind != EXPLAINING:
        return f"'{title}' has the kind '{it['kind']}'. The one kind is {EXPLAINING}; a ruling item carries none."
    if kind:
        for k in ("why", "wrong", "instead"):
            if it.get(k):
                return (f"'{title}' is an explaining item, and carries a {k}. It rules nothing: "
                        "a choice of mine is its own ruling item, after it.")
    elif not next_item and (gone := [k for k in ("why", "wrong") if not (it.get(k) or "").strip()]):
        return (f"'{title}' is a ruling item with no {' and no '.join(gone)}. A recommendation with no case "
                f"is an opinion: write {' and '.join(gone)}, why it holds and the one fact that flips it.")
    if untitled(it):
        return (f"'{title}' has a picture with no title. Its title, what it shows and how to read it, "
                "is the first line under its fence: Figure: …")
    # I read a chart far faster than lines. Every item carries one.
    if not next_item and "```mermaid" not in show:
        return (f"'{title}' has no chart. Every item carries one, in its show: a `mermaid` fence opening "
                "`flowchart TB`, its Figure line under it.")
    tables = [(k, rows) for k in GIVEN if "|" in (it.get(k) or "")
              for _, _, rows in pictures.tables(it[k].split("\n"))]
    if any(pictures.steps(rows) for _, rows in tables):
        return f"'{title}' has a table of steps. Steps in order take a chart, a `mermaid` fence opening `flowchart TB`."
    # Every ruling picks against something. I read that in columns, open under the chart, never in folded lines.
    if not kind and not next_item and not any(pictures.compares(rows) for k, rows in tables if k == "show"):
        return (f"'{title}' compares nothing. A ruling item carries a comparison table in its show, under its chart: "
                "`| Point | Today | Proposed |`, with a Peers column once peers were read, a My co-founder column "
                "once my co-founder answered, or Instead where nothing exists today. Then its Figure line.")
    if (count := sentences.title_words(title)) > SHORT:
        return f"'{title}' has a title of {count} words. The title is the answer: cut it to {SHORT} words or fewer."
    for k in ("question", "phase1", "decision", "why", "wrong", "out"):
        for shown, count in prose_sentences(sentences.prose(it.get(k) or "")):
            if count > sentences.SENTENCE_HOLD:
                return (f"'{title}' has a sentence of {count} words in its {k}: \"{shown}\". "
                        f"Cut it to {sentences.SENTENCE_MAX} words or fewer. Never split it.")
    reason, *facts = sentences.prose(it.get("why") or "") or [""]
    if len(facts) > FACTS:
        return f"'{title}' has a Why of {len(facts)} facts. Keep its reason line, then {FACTS} facts at most."
    if reason and not AXES.search(it["why"]):
        return (f"'{title}' has a Why naming none of my axes. Name what I want, "
                "fast or slow, tokens, friendly, or mistakes, in its lines.")
    after = " ".join((it.get("after") or "").split())
    if after and not AFTER.fullmatch(after):
        at = (re.search(r"\d+", after) or re.search(r".+", after))[0]
        return (f"'{title}' sits after item {at}, and names no need. Write: after: item {at} · result: "
                "<what it uses>, or · file: <the path both change>, or · held by your word alone.")
    keys = cited(it, only_key=True)
    if len(keys) > KEYS:
        return f"'{title}' marks {len(keys)} sources key. Mark {KEYS} at most: what a verdict must read."
    if missing := [word for word, full, _ in keys if not os.path.isfile(full)]:
        return f"'{title}' marks a key source no file holds: {', '.join(missing)}. Name a file that exists."
    for word, full, at in cited(it):
        if not at and (count := length(full)) > LONG:
            return (f"'{title}' cites {word}, {count} lines long, and no line of it. "
                    f"Name the line it rests on: {word}:120, or {word}:120-140.")
    return ""

def length(path: str) -> int:
    try:
        with open(path, "rb") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0

def source_lines(it: dict):
    return (s.strip().lstrip("-•* ") for s in str(it.get("sources") or "").split("\n"))

def keyed(it: dict) -> bool:
    """Whether the item's writer marked any source key: then only those gate a verdict."""
    return any(s.startswith(KEY) for s in source_lines(it))

def kept(full: str) -> str:
    # A stop moves a seat's work into its stopper's reports/<its title>/, and the seat may be reused.
    rel = os.path.relpath(full, transcripts.ROOT)
    m = re.match(r"\.claude/state/sessions/(\d{2})/(.+)$", rel)
    if not m:
        return ""
    found = glob.glob(os.path.join(transcripts.ROOT, ".claude/state/sessions/*/reports",
                                   f"{m.group(1)}-*", m.group(2)))
    return max(found, key=os.path.getmtime) if found else ""

def cited(it: dict, seen: frozenset = frozenset(), only_key: bool = False) -> list:
    """Each file an item's sources name, as (the source as written, its whole path, the lines it cites or None)."""
    # A source is its line's longest run of words that was read, in SEEN, or exists, so a path keeps
    # its spaces; else its first word. A web address, a folder, and words naming no path are no file:
    # a plain phrase's first word, read as a file, refused every verdict on its wave.
    def clean(words: list) -> tuple:
        word = " ".join(words).strip("`").rstrip(",;.)`")
        at = re.search(r":(\d+)(?:-(\d+))?$", word)
        path = word[:at.start()] if at else word
        lines = (int(at.group(1)), int(at.group(2) or at.group(1))) if at else None
        return path, os.path.normpath(os.path.join(transcripts.ROOT, os.path.expanduser(path))), lines

    out = []
    for line in source_lines(it):
        if only_key and not line.startswith(KEY):
            continue
        words = line.removeprefix(KEY).split()
        for size in range(len(words), 0, -1):
            word, full, at = clean(words[:size])
            if full in seen or os.path.exists(full) or (size == 1 and re.search(r"/|\.\w+$", word)):
                if word and not WEB.match(word) and not os.path.isdir(full):
                    out.append((word, full, at))
                break
    return out

# An item's after names each item it sits after, then its need: what of
# it the item uses, the path both change, or my order naming no need.
NEED = r"item \d+ · (?:result: \S.*?|file: \S+|held by your word alone)"
AFTER = re.compile(rf"{NEED}(?:; {NEED})*")

def strays(words: str) -> str:
    found = dict.fromkeys(POINTS.findall(words))
    if not REFUSALS_ON or not found:
        return ""
    return (f"Its words point outside themselves: {', '.join(f'"{f}"' for f in found)}. "
            "Its reader sees only these words, so restate it whole, for this item alone.")

# A feedback's labels, in order: its thinker reworks from these words alone.
# Peers stands only when peers apply, so it is never required.
LABELS = ("**Wrong**:", "**Fix**:", "**Source**:")

def unshaped(words: str) -> str:
    missing = []
    for label in LABELS:
        # A missing label must not consume lines needed for the next one.
        if match := re.search(r"^[^\S\n]*" + re.escape(label) + ".*$", words, re.M):
            words = words[match.end():]
        else:
            missing.append(label)
    if not missing:
        return ""
    return (f"A feedback on an item opens three bold labels, in order, each at a line's start: "
            f"{', '.join(LABELS)}, then **Peers**: when peers apply. "
            f"Missing or out of order: {', '.join(missing)}. Nothing was placed.")

LABEL = re.compile(r"^\s*\*\*(Wrong|Fix|Source|Peers)\*\*:\s*(.*)$")

def labelled(words: str) -> list:
    if unshaped(words):
        return []
    parts = []
    for line in words.split("\n"):
        if m := LABEL.match(line):
            parts.append((m.group(1), [m.group(2)] if m.group(2).strip() else []))
        elif line.strip() and parts:
            parts[-1][1].append(line.strip())
        elif line.strip():
            return []
    return parts

def validated(it: dict) -> str:
    title = whole(it)
    reject_if(unfit(it, title))
    return title

def fix(nn: str, item: str) -> None:
    _, got = parse(sys.stdin.read())
    require(len(got) == 1, "fix takes one item on stdin, opening with '## ' and its title.")
    validated(got[0])
    reject_if(through(nn, {"act": "fix", "n": item, "text": dump(0, {}, got)}))
    print(f"Item {item} fixed.")

def divided(text: str) -> str:
    # A table draws only on its divider, as lib/pictures.py's tables() reads it.
    lines, out, fenced = text.split("\n"), [], False
    for i, line in enumerate(lines):
        out.append(line)
        if line.lstrip().startswith("```"):
            fenced = not fenced
        heading = line.lstrip().startswith("|") and not (i and lines[i - 1].lstrip().startswith("|"))
        under = lines[i + 1] if i + 1 < len(lines) else ""
        if (not fenced and heading and not pictures.RULE.match(line)
                and under.lstrip().startswith("|") and not pictures.RULE.match(under)):
            indent = line[:len(line) - len(line.lstrip())]
            out.append(indent + "|" + "---|" * len(pictures.cells(line)))
    return "\n".join(out)

def write(nn: str, then_line: str) -> None:
    text = divided(sys.stdin.read())
    wave, _, was, _ = newest(nn)
    require(not wave or was.get("closed"), f"Wave {wave} is still open. Fold it and close it first.")
    # What comes next opens the wave, above its first item: "next: …".
    allowed = GIVEN + ("next",)
    for line in text.splitlines():
        if line.startswith("## "):
            allowed = GIVEN
        key, sep, _ = line.partition(":")
        if sep and line[:1].isalpha() and key.strip().lower() not in allowed:
            fail(f"'{key.strip()}' is no field. The fields: {', '.join(GIVEN)}.")
    top, items = parse(text)
    coming = top.get("next", "")
    # What comes next is my side note's, never an item: it takes no agree and
    # no number. A last item still asking it, the older way, moves there.
    if items and items[-1].get("question", "").strip() == NEXT:
        last = items.pop()
        title = validated(last)
        coming = coming or "\n".join(filter(None, (title, last.get("show", ""))))
    if coming.split("\n")[0].strip(" .").lower() == "nothing":
        coming = ""
    require(items, "No item came in. Each opens with '## ' and its title.")
    # Five at most. The rest wait for the next wave.
    require(len(items) <= 5, f"{len(items)} items came in. A wave holds five, then my side note. The rest wait.")
    used = (int(n) for _, path in waves(nn) for n in NUMBERED.findall(Path(path).read_text()))
    first = max(used, default=0) + 1
    for n, it in enumerate(items, first):
        it["n"], it["title"] = str(n), validated(it)
    os.makedirs(folder(nn), exist_ok=True)
    head = {"sent": "", "then": then_line, "next": coming}
    # A wave closed from chat, never answered there, is replaced by this one.
    if was.get("reason") and not was.get("answered"):
        head["replaces"] = f"{wave} · {was['reason']}"
    registry.write_whole(os.path.join(folder(nn), f"wave-{wave + 1}.md"), dump(wave + 1, head, items))
    last = first + len(items) - 1
    print(f"Wave {wave + 1} written: " + (f"items {first} to {last}." if last > first
                                          else f"item {first}."))

def answers(nn: str, since: int = 0) -> None:
    found = waves(nn)
    if not found:
        print("No wave yet.")
        return
    selected = (w for w in found if w[0] >= since) if since else found[-1:]
    for wave, path in selected:
        head, items = parse(Path(path).read_text())
        state = "closed" if head.get("closed") else "sent" if head.get("sent") else "waiting on you"
        print(f"Wave {wave} · {state}")
        # A picture my words name is printed as its path, to be opened.
        if head.get("whole"):
            print_lines("Whole answer:", pics.whole(nn, head["whole"]))
        said([{**it, "feedback": pics.whole(nn, it.get("feedback", ""))} for it in items])
        noted({**head, "note": pics.whole(nn, head.get("note", ""))})
        for line in rows(head):
            print(f"Driver's row, for your advisor: {line}")

def rows(head: dict) -> list:
    return [x for x in head.get("row", "").split("\n") if x.strip()]

ONE_SESSION = ("Session {nn}'s plan runs one session at a time: no stage holds two missions. It needs no driver. "
               "Launch one session yourself, through session-launch, carrying its missions in order: "
               "knowledge/0010-playbook/0013-thinking/the-hand-over.md, under \"How it goes out\". Nothing was saved.")

def one_session(nn: str, line: str) -> str:
    try:
        message = str(json.loads(line).get("message", ""))
    except (ValueError, AttributeError):
        return ""
    stages = plans.plan(nn).get("stages") or []
    lone = stages and not any(len(s.get("missions") or []) > 1 for s in stages)
    return ONE_SESSION.format(nn=nn) if lone and message.startswith("/team-drive take") else ""

def waiting_wave(nn: str) -> tuple:
    wave, path, head, items = newest(nn)
    require(wave and not head.get("sent"), f"Session {nn} has no wave waiting on me.")
    return wave, path, head, items

def wave_item(wave, items, n):
    for it in items:
        if it["n"] == n:
            return it
    fail(f"Wave {wave} has no item {n}.")

def ride(nn: str) -> None:
    line = sys.stdin.read().strip()
    try:
        ok = "\n" not in line and isinstance(json.loads(line), dict)
    except ValueError:
        ok = False
    require(ok, "A driver's row is one JSON object, on one line, on stdin. Nothing was saved.")
    waiting_wave(nn)
    reject_if(through(nn, {"act": "row", "text": line}))
    print("Driver's row written, for your advisor.")

def print_lines(label: str, value: str):
    print(label)
    if value:
        print("  " + value.replace("\n", "\n  "))

def noted(head: dict) -> None:
    note = head.get("note", "")
    print_lines("Side note:" if note else "Side note: none.", note)

def said(items: list) -> None:
    for it in items:
        fb = it.get("feedback", "")
        word = ("agreed, and feedback:" if fb and it.get("agree") == "yes"
                else "feedback:" if fb
                else "agreed" if answered(it) else "unanswered")
        print_lines(f"{it['n']} · {word}", fb)

def close(nn: str, chat: bool = False, why: str = "", answered: bool = False) -> None:
    wave, path, head, items = newest(nn)
    require(wave and (head.get("sent") or chat), "No sent wave to close. One closed in chat takes --chat.")
    unsent = not head.get("sent")
    why = " ".join(why.split()) or (ANSWERED if answered else "")
    if unsent and not head.get("closed") and not why:
        fail('A wave closed from chat takes its reason: --why "…", in one line. '
             "Answered in chat, it takes --answered instead. Nothing was closed.")
    if not head.get("closed"):
        # Lines in, and nothing else touched. A sent wave is my record.
        lines = Path(path).read_text().split("\n")
        at = next(i for i, line in enumerate(lines) if line.startswith("sent:"))
        if unsent:
            lines[at] = "sent: chat"
            lines.insert(at + 1, f"reason: {why}" + ("\nanswered: yes" if answered else ""))
        lines.insert(at + 1, "closed: yes")
        registry.rewrite(path, "\n".join(lines))
    agreed = sum(1 for it in items if it.get("agree") == "yes")
    print(f"Wave {wave} closed{' from chat' if unsent else ''}: {agreed} of {len(items)} agreed.")

# An outside AI signs an opinion by its name, as Codex: it holds no session.
OUTSIDE = re.compile(r"[A-Z][A-Za-z]{1,19}")
UNPROVEN = "Files not proven read"

def signs(by: str) -> bool:
    return bool(re.fullmatch(r"\d{2}", by) or OUTSIDE.fullmatch(by))

def feedback(verdict, refusal):
    if verdict != "feedback":
        return ""
    words = sys.stdin.read().strip()
    require(words, refusal)
    return words

def propose(nn: str, item: str, verdict: str, by: str, why: str, whole_wave: bool = False) -> None:
    # An outside AI has no transcript for unread() or checked() to read: the page marks it UNPROVEN.
    outside = bool(OUTSIDE.fullmatch(by))
    words = feedback(verdict, "A feedback proposal takes its words on stdin.")
    reject_if(strays(words))
    if found := ending.refused(f"{words}\n{why}"):
        fail(ending.refusal(found))
    if verdict == "feedback" and item != NOTE and words != MOVED:
        reject_if(unshaped(words))
    wave, path, head, items = waiting_wave(nn)
    it = head if item == NOTE else wave_item(wave, items, item)
    left, gone = ([], []) if outside or it is head else unread(by, it)
    if left:
        fail(f"Item {item} cites files session {by} never read whole, nor at the lines it cites:\n"
             + "".join(f"  {f}\n" for f in left)
             + "Read each whole with Read, or at its cited lines, then propose again. Nothing was placed.")
    rests, clashes = ([], []) if outside else checked(nn, wave, path, item, items, verdict, by, why, words)
    sid = (registry.entries().get(by) or {}).get("session_id", "")
    fields = {"by": by, "whole": "yes" if whole_wave else "", "session": sid,
              "as": role(by), "why": " ".join(why.split())}
    lines = [verdict, *(f"{k}: {v}" for k, v in fields.items() if v)]
    for k, values in (("clash", clashes), ("gone", gone), ("rests", rests)):
        lines.extend(f"{k}: {v}" for v in values)
    # A blank line is ">" alone, as the wave file keeps it.
    if words:
        lines.extend(f"> {w}".rstrip() for w in words.split("\n"))
    text = "\n".join(lines)
    reject_if(through(nn, {"act": "propose", "n": item, "text": text}, 10))
    wave, _, head, items = newest(nn)
    target = head if item == NOTE else next(it for it in items if it["n"] == item)
    if not any(o["text"] == text for o in opinions(target)):
        fail(f"{'The side note' if item == NOTE else f'Item {item}'}'s proposal did not land.")
    print("Side note proposed." if item == NOTE else f"Item {item}: {verdict} proposed.")
    if clashes:
        print("Flagged: it opposes a ruling of mine, shown in red above it on my page. Say in your turn "
              "that it landed flagged. A driver never rules this item for me.")
    if gone:
        print(f"Its source is gone, marked on my page: {', '.join(gone)}.")

# A web address in an item's sources: a scheme, or a domain before its first slash.
WEB = re.compile(r"^(?:[a-z][\w+.-]*://|[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}/)", re.I)

def checked(nn: str, wave: int, path: str, item: str, items: list, verdict: str, by: str, why: str,
            words: str) -> tuple:
    """(The ruled lines a verdict rests on, the ruled lines it opposes), once its lib/checks.py check ran."""
    it = next((it for it in items if it["n"] == item), None)
    # A wave's file keeps its birth through every answer: registry.rewrite() gives it back.
    born = os.stat(path)
    said = checks.spoke(by, getattr(born, "st_birthtime", born.st_mtime))
    if not checks.needed(verdict, said) or not checks.loaded(by):
        return [], []
    what = "The side note" if item == NOTE else f"Item {item}"
    brief, result = checks.named(by, nn, wave, item)
    text = checks.brief(nn, wave, "its side note" if item == NOTE else f"item {whole(it)}",
                        "\n".join([f"## {whole(it)}"] + [f"{k}: {it[k]}" for k in GIVEN if it.get(k)]) if it else "",
                        verdict, why, words, said, os.path.relpath(result, transcripts.ROOT))
    checks.keep(brief, text)
    state, lines = checks.result(result, checks.digest(text))
    if not state or not checks.launched(by, os.path.getmtime(brief)):
        # A result no helper wrote answers nothing: its brief is handed over again.
        left = " ".join(os.path.relpath(b, transcripts.ROOT)
                        for b in dict.fromkeys([*checks.waiting(by, nn, wave), brief]))
        fail(f"{what} waits on its check: a verdict lands under my name only once a fresh helper passed it.\n"
             f"Propose every verdict of this answer first. Then launch one agent, of type {checks.CHECKER}, "
             f"with the last line this printed: \"Check these briefs: {left}\"\n"
             "Then propose each again, word for word. Nothing was placed.")
    # A flagged verdict still lands: the lines it opposes show in red above it, and I rule.
    if state == checks.FLAGGED:
        return [], checks.found(lines) or [" ".join(line.split()) for line in lines if line.strip()]
    # A pass that found no ruled line says so on my page: I read that verdict as unbacked.
    return checks.found(lines) or [checks.UNBACKED], []

def unread(by: str, it: dict) -> list:
    # A long file citing no line counts as read once opened: unfit() refuses a new one, and a
    # wave written before it still takes its verdict.
    path, _ = transcripts.find(by)
    asked, shown, total = {}, {}, {}
    for record in transcripts.records(path) if path else []:
        result = record.get("toolUseResult")
        for block in (record.get("message") or {}).get("content") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("name") == "Read" and isinstance(block.get("input"), dict):
                asked[block.get("id")] = os.path.normpath(block["input"].get("file_path", ""))
            if block.get("type") != "tool_result" or not (full := asked.get(block.get("tool_use_id"))):
                continue
            if not isinstance(result, dict) or not isinstance(file := result.get("file"), dict):
                continue
            if result.get("type") == "text":
                start = int(file.get("startLine") or 1)
                shown.setdefault(full, []).append((start, start + int(file.get("numLines") or 0) - 1))
                total[full] = int(file.get("totalLines") or 0)
            else:
                shown[full], total[full] = [(1, 0)], 0

    def covered(full: str, first: int, last: int) -> bool:
        # No Read shows a line past the file's end, so a source citing one asks for the last line.
        # The file's length today counts too: it may have grown since that Read.
        end = max(total[full], length(full))
        at, last = min(first, end), min(last, end)
        for a, b in sorted(shown[full]):
            if a > at:
                break
            at = max(at, b + 1)
        return at > last

    left, gone = [], []
    # Key sources alone gate a verdict when the writer marked any. A file a stop moved is read where
    # it was kept; one gone everywhere never blocks, and the verdict carries its mark instead.
    for word, full, at in cited(it, frozenset(shown), only_key=keyed(it)):
        if full not in shown and not os.path.exists(full):
            if not (full := kept(full)):
                gone.append(word)
                continue
            word = os.path.relpath(full, transcripts.ROOT)
        if full not in shown:
            left.append(f"{word} · never opened")
        elif at and not covered(full, *at):
            left.append(f"{word} · never read at {at[0]}" + (f" to {at[1]}" if at[1] != at[0] else ""))
        elif not at and total[full] <= LONG and not covered(full, 1, total[full]):
            read = sum(b - a + 1 for a, b in shown[full])
            left.append(f"{word} · read {min(read, total[full])} of {total[full]} lines")
    return left, gone

def through(nn: str, form: dict, timeout: float = 45) -> str:
    # Through 1100 while it is up, so it lands between my keystrokes, never over them. With 1100
    # down, or for an outside AI's own wave, it is taken here: 1100 refuses every press from inside the lock.
    if os.environ.get("LAYER_SESSION") or not ports.answering(serve.PORT):
        got = take(nn, {k: [v] for k, v in form.items()})
        return got.run() if isinstance(got, serve.Typing) else got
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{serve.PORT}{serve.address('clarify', nn)}",
                               data=urllib.parse.urlencode(form).encode(), timeout=timeout)
    except urllib.error.HTTPError as e:
        if e.code != 409:
            raise
        return e.read().decode()
    return ""

def answer_form(item, verdict, words):
    if verdict == "agree":
        return {"act": "agree", "n": item, "on": "yes"}
    return {"act": "feedback", "n": item, "text": words}

def rule(nn: str, item: str, verdict: str, by: str = "") -> None:
    words = feedback(verdict, "Feedback takes its words on stdin.")
    wave, _, head, items = waiting_wave(nn)
    if item == NOTE:
        # One proposed side note, ruled as an item is: taken, or skipped.
        reject_if(through(nn, {"act": verdict, "by": by}))
        print(f"Side note from session {by}: {'taken' if verdict == 'take' else 'skipped'}.")
        return
    it = wave_item(wave, items, item)
    # The wave's own session marks my chat words; only another session ruling for me is a driver.
    driver = registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", "")) != nn
    if driver and any(o["clash"] for o in opinions(it)):
        fail(f"Item {item} opposes a ruling of mine, flagged in red on my page. A driver never rules it for me: "
             "it goes to me. Nothing was marked.")
    # Clear the previous choice first, even when an older page handles the press.
    if verdict == "agree" and it.get("feedback"):
        through(nn, {"act": "feedback", "n": item, "text": ""})
    if verdict == "feedback" and it.get("agree") == "yes":
        through(nn, {"act": "agree", "n": item, "on": ""})
    through(nn, answer_form(item, verdict, words))
    print(f"Item {item}: {verdict}.")

def holds_send(wave, head, items, *, click=False):
    end = " Nothing was typed." if click else ""
    left = [it["n"] for it in items if not answered(it)] if not head.get("whole") else []
    if left:
        return f"Wave {wave} still waits on item {', '.join(left)}." + end
    # A side note proposed waits as an item does: never skipped unseen.
    if waiting := pending(head):
        remedy = "take it, or skip it." if click else "rule NN --note --take MM, or --skip MM."
        authors = ", ".join(o["by"] for o in waiting)
        return f"Wave {wave} still waits on a side note proposed by session {authors}: {remedy}{end}"
    return ""

def send(nn: str) -> None:
    wave, _, head, items = waiting_wave(nn)
    reject_if(holds_send(wave, head, items))
    if why := through(nn, {"act": "send"}):
        fail(f"Wave {wave} was not sent. {why}")
    print(f"Wave {wave} sent. {typed(newest(nn)[2])} typed into session {nn}'s pane.")

# A wave's sent line while its Send types: claimed, not yet typed.
TYPING = "typing"

@contextlib.contextmanager
def one_send(path: str):
    # The lock file sits beside the waves, since each write swaps the wave's own.
    fd = os.open(Path(path).with_name(".send.lock"), os.O_RDWR | os.O_CREAT, 0o644)
    with os.fdopen(fd, "r+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield

def claim(nn: str, path: str, wave: int, *, expected="", mark=TYPING):
    # Only the holder of the expected state can change it, even after a delayed reply.
    with one_send(path):
        now, where, head, items = newest(nn)
        if now != wave or (head.get("sent") or "") != expected:
            return None
        head["sent"] = mark
        registry.rewrite(where, dump(now, head, items))
        return head

def one(form: dict, name: str) -> str:
    return (form.get(name) or [""])[0]

def send_wave(nn, wave, path, head, items, form):
    if not items:
        return f"Wave {wave} holds no items. Nothing was typed."
    if why := holds_send(wave, head, items, click=True):
        return why
    # A page behind the file never sends what it no longer shows.
    if (worn := one(form, "worn")) and worn != key(nn):
        return "This wave changed since this page drew it. Nothing was typed. Read it again, then send."
    # The pane is the session's own, as it stands now. Never panes.me(),
    # which is whichever pane happened to start 1100. With Claude gone
    # from it, its shell would run the line as a command. With a dialog
    # waiting there, Return would approve its first option.
    why, _, pane = page.typable(nn, ("idle", "shell", "busy"))
    if why:
        return why
    # The wave is claimed before its line types, so a second Send, a
    # double click or a retry, finds it sent and types nothing.
    claimed = claim(nn, path, wave)
    if claimed is None:
        return f"Session {nn} has no wave waiting on you. Nothing was typed."
    line = pics.whole(nn, typed(claimed))

    def say() -> str:
        return "" if panes.say(pane, line, clear=True) else page.gone(nn)

    def sent(said: str) -> str:
        # Typed, the claim becomes sent. Never typed, it is given back,
        # so the wave can be sent again.
        claim(nn, path, wave, expected=TYPING, mark="" if said else "yes")
        return said
    return serve.Typing(say, sent)

def take(nn: str, form: dict):
    wave, path, head, items = newest(nn)
    act, n, text = (one(form, k) for k in ("act", "n", "text"))
    if not wave or head.get("sent"):
        return f"Session {nn} has no wave waiting on you. Nothing was {'typed' if act == 'send' else 'saved'}."
    if act == "picture":
        return pics.picture(nn, form)
    if act == "send":
        # Send claims the wave, then types, so a second Send finds it sent. The typing runs off
        # 1100's draw queue, serve.Typing's.
        return send_wave(nn, wave, path, head, items, form)
    if act in ("feedback", "note"):
        text = "\n".join(map(str.rstrip, text.replace("\r\n", "\n").strip("\n").split("\n")))
    # A note proposed sits on the head, as an item's opinions sit on it.
    if act in ("agree", "feedback", "propose", "fix"):
        it = head if act == "propose" and n == NOTE else next((i for i in items if i["n"] == n), None)
        if it is None:
            return f"Wave {wave} has no item {n or 'unnamed'}. Nothing was saved."
    elif act not in ("note", "take", "skip", "row"):
        return "This page takes no such press. Nothing was saved."
    if act == "note":
        head["note"] = text
    elif act in ("take", "skip"):
        # One proposed side note, taken under my words or skipped, by its session.
        by = one(form, "by")
        p = next((o for o in opinions(head) if o["by"] == by), None)
        if p is None:
            return f"Wave {wave} holds no side note from session {by or 'unnamed'}. Nothing was saved."
        if act == "skip":
            head["skipped"] = " ".join(sorted({*head.get("skipped", "").split(), by}))
        else:
            # A whole answer is kept apart from my side note, which stays mine to edit.
            k = "whole" if p["whole"] else "note"
            if p["words"].strip() not in head.get(k, ""):
                head[k] = "\n".join(x for x in (head.get(k, ""), p["words"].strip()) if x)
    elif act == "row":
        # A launch row for my advisor, on the wave's own line, kept once.
        line = text.strip()
        if refused := one_session(nn, line):
            return refused
        existing = rows(head)
        if not line or line in existing:
            return ""
        head["row"] = "\n".join([*existing, line])
    elif act == "fix":
        if answered(it) or it.get("proposed"):
            return f"Item {it['n']} holds an answer. Nothing was changed."
        _, got = parse(text)
        if len(got) != 1:
            return "A fix takes one item. Nothing was changed."
        items[items.index(it)] = dict(got[0], n=n, title=whole(got[0]))
    elif act in ("agree", "feedback"):
        # An agreement from a wave written by hand never undoes by a
        # click. Only feedback reopens it.
        if act == "agree" and it.get("status") == "agreed":
            return ""
        # The press says what it means, agreed or not. A toggle, on a
        # page drawn before a controller answered, would undo its answer.
        # An agree and a feedback never stand together: each clears the other.
        other = "feedback" if act == "agree" else "agree"
        it[act] = text if act == "feedback" else "yes" if one(form, "on") == "yes" else ""
        if it[act]:
            it[other] = ""
    else:
        new = opinions({"proposed": text.replace("\r\n", "\n").strip()})
        if len(new) != 1:
            return "A proposal takes one verdict. Nothing was saved."
        if it is head and (new[0]["v"] != "feedback" or not new[0]["words"].strip()):
            return "A side note proposed takes its words. Nothing was saved."
        held = opinions(it)
        mine = [i for i, o in enumerate(held) if same_author(o, new[0])]
        if len(held) - len(mine) >= CAP:
            others = [o for i, o in enumerate(held) if i not in mine]
            what = "The side note" if it is head else f"Item {it['n']}"
            return (f"{what} holds {CAP} opinions already, from sessions "
                    f"{', '.join(o['by'] for o in others)}. Nothing was saved.")
        # Its own earlier opinion is replaced where it stood, so none moves.
        at = mine[0] if mine else len(held)
        held[at:at + 1] = new
        it["proposed"] = "\n".join(o["text"] for o in held)
        if it is head:
            # A session proposing again is heard again: its skip is lifted.
            head["skipped"] = " ".join(b for b in head.get("skipped", "").split() if b != new[0]["by"])
    # Swapped in whole, so no reader ever meets half a wave.
    registry.rewrite(path, dump(wave, head, items))
    return ""

# The feedback a team lead gives an item my rulings cannot answer, word for
# word, as team-drive Step 3 holds it. It passes the item to me, and
# answers nothing.
MOVED = "This one moves to chat. My answer comes there. Go on with everything else."

# The reason a wave closed with --answered carries: it replaces nothing.
ANSWERED = "You answered it in chat."

# The most sessions whose opinions one item holds.
CAP = 8

# The side note's name, where an item takes its number: its box, its rail
# entry, and propose --note.
NOTE = "note"

# Where one opinion starts, in an item's proposed field: its verdict alone.
VERDICT = re.compile(r"\n(?=(?:agree|feedback)[^\S\n]*$)", re.I | re.M)
# The role an opinion names when my advisor gave it: its "as:" line.
ADVISOR = "advisor"
# The role it names when a second advisor gave it.
SECOND = "second advisor"

def role(by: str) -> str:
    title = (registry.entries().get(by) or {}).get("title", "")
    advisor = page.tool("advisor-page")
    return SECOND if advisor.second(title) else ADVISOR if advisor.seated(title) else ""

def opinions(it: dict) -> list:
    out = []
    for text in VERDICT.split(str(it.get("proposed") or "")):
        if not text.strip():
            continue
        first, *rest = text.split("\n")
        values = {}
        for line in rest:
            key, sep, value = line.partition(":")
            if sep:
                values.setdefault(key, []).append(value.strip())

        def field(k):
            return " ".join(values.get(k, []))

        # Its kept mark first, so it keeps its place once its session stops.
        held = field("as") if field("as") in (ADVISOR, SECOND) else role(field("by"))
        out.append({"v": first.strip().lower(), **{k: field(k) for k in ("by", "session", "why")},
                    **{k: values.get(k, []) for k in ("rests", "clash", "gone")},
                    "advisor": bool(held), "second": held == SECOND, "whole": field("whole") == "yes",
                    "words": "\n".join(re.sub(r"^>\s?", "", line) for line in rest if line.startswith(">")),
                    "text": text})
    return out

def same_author(o: dict, new: dict) -> bool:
    """Whether opinion O and NEW come from one session: same number, held still by O's session or successor."""
    if o["by"] != new["by"]:
        return False
    if not o.get("session") or o["session"] == new.get("session"):
        return True
    return follow.same({"session": o["session"]}, registry.entries().get(o["by"]), o["by"])

def votes(it):
    # The card, rail and script must see the same authors throughout a draw.
    return it["opinions"] if "opinions" in it else opinions(it)

def suggested(it: dict) -> tuple:
    said = {(o["v"], " ".join(o["words"].split())) for o in votes(it)}
    return said.pop() if len(said) == 1 else ("", "")

def proposes(it: dict) -> bool:
    """Whether an item's proposal answers it, once taken. Moving it to chat answers nothing."""
    verdict, words = suggested(it)
    return verdict == "agree" or verdict == "feedback" and bool(words) and words != MOVED

def pending(head: dict) -> list:
    # A side note is never skipped unseen: an empty one waits until each proposal is skipped.
    if head.get("note", "").strip() or head.get("whole", "").strip():
        return []
    skipped = head.get("skipped", "").split()
    return [o for o in votes(head) if o["by"] not in skipped]

def agreed_note(head: dict) -> str:
    said = {" ".join(o["words"].split()) for o in pending(head)}
    return said.pop() if len(said) == 1 else ""

def ready(nn: str) -> bool:
    wave, _, head, items = newest(nn)
    return bool(wave and not head.get("sent") and items
                and all(answered(it) or proposes(it) for it in items)
                and (not pending(head) or agreed_note(head)))

def take_all(nn: str) -> str:
    wave, _, head, items = newest(nn)
    if not wave or head.get("sent"):
        return f"Session {nn} has no wave waiting on you. Nothing was sent."
    if not ready(nn):
        return (f"Wave {wave} has an item with no answer and no proposal, "
                "or side notes proposed that differ. Nothing was sent.")
    for it in items:
        if not answered(it):
            form = answer_form(it["n"], *suggested(it))
            take(nn, {key: [value] for key, value in form.items()})
    for o in pending(head)[:1]:
        take(nn, {"act": ["take"], "by": [o["by"]]})
    return take(nn, {"act": ["send"]})

def key(nn: str) -> str:
    """The wave as it stands, worn by Send so a page behind the file never sends."""
    wave, _, head, items = newest(nn)
    answers = [it.get(k, "") for it in items for k in ("agree", "feedback", "proposed")]
    answers.extend(head.get(k, "") for k in ("note", "proposed", "skipped"))
    given = hashlib.sha1("\n".join(answers).encode()).hexdigest()[:12]
    return (f"{wave}:{head.get('sent', '')}:{head.get('closed', '')}:{given}:{successor.driven(nn)}"
            f":{successor.topics().get(nn, '')}")

def band(by: str, topic: str) -> str:
    if not by:
        return ""
    scope = f" on {topic}. Items off it are yours." if topic else ", and answers this wave."
    return f"{by} drives this session{scope}"

# ---- the page ------------------------------------------------------------------
#
# 1100 draws every item itself, so a change lands part by part:
# lib/live.py. The page's own script,
# .claude/pages/scripts/clarify.js, then only moves about the page, saves my words
# and sends each press. It draws what the browser alone can: the charts,
# .claude/pages/scripts/charts.js's.
FENCE = re.compile(r"```(\w*)", re.A)
FIGURE = re.compile(r"\s*Figure:\s*(.*)")
# The tree standard: a marker says what changes, after the name, past two
# spaces, or first on the line, as a diff puts it. An unmarked line dims.
# A tree's legend: each mark, the class lib/pictures.py draws it with, its word.
TREE_MARKS = {"+": ("add", "New"), "~": ("chg", "Changes"), "-": ("del", "Goes")}

def tabled(kind: str, text: str) -> list:
    # Keep the parsed cells for rendering. Mermaid labels may themselves contain pipes.
    lines = text.split("\n")
    tables = pictures.tables(lines) if "|" in text and kind != "mermaid" else []
    if kind == "table":
        return [["table", tables[0][2]]]
    if kind and len(tables) == 1:
        first, end, rows = tables[0]
        if not "".join(lines[:first] + lines[end:]).strip():
            return [["table", rows]]
    if kind or not tables:
        return [[kind, text]]
    parts, at = [], 0
    for first, end, rows in tables:
        if at < first:
            parts.append(["", "\n".join(lines[at:first])])
        parts.append(["table", rows])
        at = end
    if at < len(lines):
        parts.append(["", "\n".join(lines[at:])])
    return parts

def colour(it: dict) -> str:
    """An item's colour: red for feedback, which always wins, green agreed, grey unanswered."""
    return "red" if it.get("feedback") else "green" if answered(it) else "grey"

def hint(it: dict, *, include_answered=False) -> str:
    if not it.get("proposed") or (not include_answered and colour(it) != "grey"):
        return ""
    return "green" if suggested(it)[0] == "agree" else "red"

def sources(path: str) -> list:
    # Copy needs the original source, including whitespace inside fields.
    return [s.rstrip("\n") for s in re.split(r"(?m)(?=^## )", Path(path).read_text())[1:]] if path else []

# An item's Copy: the advisor's tab, as the Explanation tab's Copy wears it,
# hung from the item's top right, the question flowing around it.
COPY_LOOK = (page.whole(page.tool("advisor-page").STYLE, r"\.atab") + "<style>\n"
        "  #items .item > .ic { float:right; margin:-20px -12px 6px 12px; padding:0; cursor:pointer; }\n"
        "  @media (hover:none) and (pointer:coarse) {\n"
        "    #items .item > .ic { width:48px; height:44px; }\n"
        "    #items .item > .ic svg { width:20px; height:20px; }\n"
        "  }\n</style>\n")

# A table: the transcript's look, page.table()'s, its text wrapping in each
# cell. Each column keeps room to read, so a table too wide for its item
# scrolls inside it, never the page. Read at the first draw: the transcript
# page loads this file as it loads, so neither can wait on the other then.
@functools.cache
def table_look() -> str:
    return (page.table() + "<style>\n"
            "  #items .nt .grid { display:block; overflow-x:auto; margin:4px 0 6px; }\n"
            "  #items .nt th, #items .nt td { white-space:normal; min-width:12ch; }\n"
            "  #items .nt code { padding:0 3px; border-radius:3px; background:var(--raised); font-size:.93em; }\n"
            "</style>\n")

# The line a replacing wave opens on, a launch row's box, a tree legend's
# marks in their colours, and Export, beside the wave's number.
OWN_LOOK = ("<style>\n"
            "  header.top.clarify .mid .wx { width:28px; height:24px; margin-left:10px; padding:0; vertical-align:middle; }\n"
            "  @media (hover:none) and (pointer:coarse) { header.top.clarify .mid .wx { width:44px; height:44px; } }\n"
            "  #items p.replaces { margin:0 0 14px; padding:8px 12px; border-left:3px solid var(--gold);"
            " background:var(--panel); color:var(--text); font-size:14px; }\n"
            "  #items .arow { margin:18px 0; padding:10px 14px; border:1px dashed var(--line); border-radius:5px;"
            " color:var(--dim); font-size:13px; }\n"
            "  #items .arow p { margin:0 0 6px; }\n"
            "  #items .arow p.k { font-weight:700; text-transform:uppercase; letter-spacing:.06em; font-size:11px; }\n"
            "  #items .lg b.add { color:var(--green); }\n"
            "  #items .lg b.chg { color:var(--gold); }\n"
            "  #items .lg b.del { color:var(--red); }\n"
            "  #items .lg b.dim { color:var(--dim); font-weight:400; }\n"
            "</style>\n")

def lines(s):
    return [x.strip() for x in str(s or "").split("\n") if x.strip()]

def bullets(s):
    return [re.sub(r"^[-•]\s*", "", x) for x in lines(s)]

def drawn(nn: str) -> str:
    wave, path, head, items = newest(nn)
    if head.get("sent"):
        wave, path, head, items = 0, "", {}, []
    items = [dict(it, opinions=opinions(it)) for it in items]
    known = {it["n"] for it in items}
    esc = page.esc

    def go(n, text=None) -> str:
        return f'<a class="link" data-go="{n}">{text or n}</a>' if str(n) in known else str(text or n)

    def number(m):
        return go(m.group())

    def named(m) -> str:
        nums = items_read.numbers(m.group(1))
        if len(nums) == 1:
            return go(nums[0], m.group(0))
        return m.group(0)[:m.start(1) - m.start()] + (
            ", ".join(go(n) for n in nums) if re.search(r"to|–|-", m.group(1))
            else re.sub(r"\d+", number, m.group(1)))

    def link(s) -> str:
        return items_read.NAMED.sub(named, esc(s))

    def ul(found, cls=""):
        return f'<ul class="b {cls}">{"".join(f"<li>{x}</li>" for x in found)}</ul>' if found else ""

    def fences(s):
        parts, buf, kind = [], [], ""
        for line in str(s or "").split("\n"):
            if not (m := FENCE.fullmatch(line.strip())):
                buf.append(line)
                continue
            if buf or kind:
                parts.extend(tabled(kind, "\n".join(buf)))
            buf, kind = [], "" if kind else m.group(1) or "text"
        if buf:
            parts.extend(tabled(kind, "\n".join(buf)))
        # A picture's title is the first line under its fence, or its table: Figure: …
        for i, (kind, text) in enumerate(parts):
            title = ""
            if kind and i + 1 < len(parts) and not parts[i + 1][0]:
                first, _, rest = parts[i + 1][1].lstrip().partition("\n")
                if m := FIGURE.fullmatch(first):
                    title = m.group(1)
                    parts[i + 1][1] = rest
            yield kind, text, title

    def tree(text: str) -> str:
        # The one tree every tab draws: lib/pictures.py's. Under it, as
        # clarify-item-look g3 v1 locked it, its legend: each mark it uses,
        # then Unchanged, for its dim lines.
        drawn = pictures.tree(text)
        if not drawn:
            return f'<pre class="pre">{esc(text)}</pre>'
        used = set(re.findall(r'<div class="(add|chg|del)">', drawn))
        keys = [f'<span class="lg"><b class="{k}">{mark}</b>{word}</span>'
                for mark, (k, word) in TREE_MARKS.items() if k in used]
        if "<div>" in drawn:
            keys.append('<span class="lg"><b class="dim">dim</b>Unchanged</span>')
        return drawn + f'<div class="legend tl">{"".join(keys)}</div>'

    def block(kind: str, text: str | list, title: str) -> str:
        drawn = (f'<pre class="mmd">{esc(text)}</pre>' if kind == "mermaid"
                 else pictures.table(text, link) if kind == "table"
                 else tree(text))
        return f'<figure class="cfig">{drawn}<figcaption>{link(title)}</figcaption></figure>' if title else drawn

    def paragraphs(words):
        return "".join(f"<p>{link(x)}</p>" for x in words)

    def with_pictures(prose):
        def render(s):
            return "".join(block(k, t, title) if k else prose(t) for k, t, title in fences(s))
        return render

    @with_pictures
    def para(text):
        return paragraphs(lines(text))

    @with_pictures
    def listed(text):
        return ul([link(x) for x in bullets(text)])

    # A part's lines, one sentence a line, each its own paragraph, or its fences drawn.
    @with_pictures
    def sentenced(text):
        return paragraphs(x for x, _ in prose_sentences(bullets(text)))

    def proposal(it: dict, p: dict, alone: bool) -> str:
        mine, theirs = (it.get("feedback") or "").strip(), p["words"].strip()
        if p["v"] == "agree":
            verdict, action, taken = "Agree", "Agree", it.get("agree") == "yes"
        elif p["whole"]:
            verdict, action = "Answers your whole wave", "answers the whole wave"
            taken = theirs in (it.get("whole") or "")
        elif it["n"] == NOTE:
            # A side note takes several notes, one under another.
            verdict, action, taken = "Side note", "into your side note", theirs in mine
        else:
            verdict, action, taken = "Feedback", "into the feedback box", mine == theirs
        outside = bool(OUTSIDE.fullmatch(p["by"]))
        who = esc(p["by"]) if outside else f'Session {esc(p["by"])}' if p["by"] else "A session"
        # My advisor's opinion wears the compass 1100 draws for my advisor.
        if p["advisor"]:
            who = (page.icon("advisor", 14)
                   + f"My {'second ' if p['second'] else ''}advisor, session {esc(p['by'])}")
        # Under its why, each ruled line its check found: where it sits, then the line.
        body = ((f'<p class="pw">{UNPROVEN}</p>' if outside else "")
                + "".join(f'<p class="pw clash">Opposes your ruling: {link(r)}</p>' for r in p["clash"])
                + "".join(f'<p class="pw gone">Its source is gone: {esc(g)}</p>' for g in p["gone"])
                + (f'<p class="pw">{link(p["why"])}</p>' if p["why"] else "")
                + "".join(f'<p class="pw">{esc(r) if r == checks.UNBACKED else "Rests on " + link(r)}</p>'
                          for r in p["rests"])
                + ("".join(small(label, paragraphs(words)) for label, words in parts) if (parts := labelled(p["words"]))
                   else f'<blockquote class="pq">{esc(p["words"])}</blockquote>' if p["words"] else ""))
        button = "✓ Taken" if taken else f"Take it · {action}"
        head = (f'<span class="pv">{who} proposes · {verdict}</span>'
                f'<button class="take" data-take="{esc(it["n"])}" data-by="{esc(p["by"])}"'
                f'{" disabled" if taken else ""}>{button}</button>')
        if it["n"] == NOTE:
            # A side note proposed takes one press, Take it or Skip, before Send opens.
            skipped = p["by"] in skips
            head += (f'<button class="take skip" data-skip="{esc(p["by"])}"'
                     f'{" disabled" if taken or skipped else ""}>{"Skipped" if skipped else "Skip"}</button>')
        cls = "prop adv" if p["advisor"] else "prop"
        if not body:
            return f'<div class="{cls}"><div class="ph">{head}</div></div>'
        return (f'<details class="{cls}"{" open" if alone else ""}><summary class="ph">{head}</summary>'
                f'{body}</details>')

    def proposals(it: dict, only_whole: bool = False) -> str:
        # My advisor's first, then each session's in its number's order: never 04 before 03.
        visible = (o for o in it["opinions"] if o["whole"] or not only_whole)
        def order(o):
            return not o["advisor"], o["second"], o["by"]

        ops = sorted(visible, key=order)
        if not ops:
            return ""
        agree = sum(o["v"] == "agree" for o in ops)
        count = (f"{page.count(len(ops), 'note')} proposed" if it["n"] == NOTE
                 else f"{agree} of {len(ops)} agree")
        return (f'<div class="opinions"><div class="oh"><span>{count}</span>'
                f'<span class="oc">{len(ops)} of {CAP} opinions</span></div>'
                f'<div class="og">{"".join(proposal(it, o, len(ops) == 1) for o in ops)}</div></div>')

    def split(s) -> str:
        def one_line(x: str) -> str:
            a, *b = re.split(r"\s*→\s*", x)
            return link(a) + (f' <span class="out">→ {link(b[0])}</span>' if b and b[0] else "")
        return ul([one_line(x) for x in bullets(s)], "split")

    def small(word: str, inner: str) -> str:
        return f'<div class="small"><span class="k">{word}</span><div>{inner}</div></div>'

    def card(it: dict, src: str) -> str:
        c, n = colour(it), esc(it["n"])
        explains = it.get("kind") == EXPLAINING
        chip = f'<span class="chip{" g" if c == "grey" else ""}">{n}</span>' + (
            f'<span class="book" title="An explaining item: it shows what exists, and rules nothing">'
            f'{page.icon("explanation", 16, "i book")}</span>' if explains else "")
        ask = it.get("question")
        copy = (f'<button type="button" class="atab cp ic" aria-label="Copy" title="Copy the item\'s source">'
                f'{page.icon("copy", 16, "i no")}{page.icon("check", 16, "i ok")}<span hidden></span></button>'
                f'<div class="txt" hidden>{esc(src)}</div>' if src else "")
        s = (copy + (f'<p class="ask">{chip}{link(ask)}</p>' if ask else "")
             + f'<h1 class="ans">{"" if ask else chip}{esc(it.get("title", ""))}</h1>'
             + (f'<div class="dec">{sentenced("Phase 1: " + it["phase1"])}</div>' if it.get("phase1") else "")
             + (f'<div class="dec">{sentenced(it["decision"])}</div>' if it.get("decision") else "") + proposals(it))
        s += para(it["show"]) if it.get("show") else ""
        if it.get("why"):
            reason, *facts = bullets(it["why"])
            s += small("Why", f"<p>{link(reason)}</p>" + "".join(f'<p class="fact">{link(x)}</p>' for x in facts))
        if it.get("wrong"):
            s += small("Wrong if", sentenced(it["wrong"]))
        for k, title, draw in (("split", '<h3 class="sub">How I read it</h3>', split),
                               ("answer", '<h3 class="sub">My answer</h3>', para),
                               ("changed", '<h3 class="sub">What changed</h3>', listed),
                               ("led", '<h2 class="sec">Led to</h2>', para)):
            if it.get(k):
                s += title + draw(it[k])
        if it.get("context") or it.get("for") or it.get("against"):
            s += '<h2 class="sec">The case</h2>'
            for k, word, draw in (("context", "Context", para), ("for", "For", listed), ("against", "Against", listed)):
                if it.get(k):
                    s += f'<div class="row"><span class="k">{word}</span><div class="v">{draw(it[k])}</div></div>'
        case = "".join(small(word, "".join(f"<p>{esc(x)}</p>" for x in bullets(it[k]))
                             if k == "sources" else sentenced(it[k])) for k, word in CASE if it.get(k))
        if case:
            s += f'<details class="case"><summary>The case</summary>{case}</details>'
        # Its foot: one switch, Agree or Feedback, never both. Feedback opens
        # the box; feedback given wins over an agree a wave carries from
        # before. The box's words are 1100's own, so the page keeps mine
        # until they land.
        mode = {"red": "feedback", "green": "agree", "grey": ""}[c]
        before = it.get("status") == "agreed"
        def side(k: str, word: str, on: str) -> str:
            lit = mode == k
            return (f'<button type="button" role="radio" data-choose="{k}" data-n="{n}" '
                    f'aria-checked="{"true" if lit else "false"}" class="{"on " + on if lit else ""}"'
                    f'{" disabled" if before and k == "agree" else ""}>{word}</button>')
        agreed_word = ("Agreed before" if before else ("✓ Understood" if explains else "✓ Agreed") if mode == "agree"
                       else "Understood" if explains else "Agree")
        return (f'<section class="item" id="t-{n}" style="--c:var(--{c})">{s}<div class="choice">'
                f'<div class="switch" role="radiogroup" aria-label="Item {n}">'
                f'{side("agree", agreed_word, "g")}{side("feedback", "Feedback", "r")}</div>'
                f'<div class="fbx"{"" if mode == "feedback" else " hidden"}><div class="lab">'
                f'<span>Your feedback on item {n}</span><span class="st"></span></div>'
                f'<textarea id="fb-{n}" data-n="{n}" placeholder="Your feedback on item {n}."'
                f'>{esc(it.get("feedback", ""))}</textarea>{pics.row()}'
                '<p class="also" hidden>Opens with agreed, so it goes as feedback. Every word you added is read.</p>'
                '</div></div></section>')

    def tab(n, label, title, c, h="", cls=""):
        return (f'<div class="tab{cls}{" g" if c == "grey" else ""}{" hint" if h else ""}" id="r-{n}" data-k="{n}" '
                f'style="--c:var(--{c});--h:var(--{h or c})" title="{esc(title)}">{label}</div>')

    def item_tab(it):
        n = esc(it["n"])
        return tab(n, n, it.get("question") or it.get("title", ""), colour(it), hint(it))

    note = head.get("note", "")
    # The side note, as proposals() reads an item: my words its feedback.
    side = dict(head, n=NOTE, feedback=note, opinions=opinions(head))
    skips = head.get("skipped", "").split()
    waiting = {o["by"] for o in pending(side)}
    # What comes after this wave: its line, then its picture.
    coming, _, pictured = head.get("next", "").partition("\n")

    def noted() -> str:
        """My side note on the whole wave, after the last item, always shown so a scroll reaches it."""
        # Named for its wave: words this device keeps for one wave's
        # note never fill the next wave's box.
        return (f'<section class="item note" id="t-note" style="--c:var(--blue)">'
                f'<h1 class="q"><span class="chip">✉</span>Your side note</h1>'
                f'<p class="ask">What comes next</p><p class="dec">{link(coming or "Nothing comes next.")}</p>'
                + (para(pictured) if pictured else "")
                + '<p class="dec">One note on the whole wave. Send types it after your verdicts, in the same message.</p>'
                + proposals(side) + '<div class="fbx"><div class="lab"><span>Your side note</span><span class="st"></span></div>'
                f'<textarea id="fb-note-{wave}" data-n="note" placeholder="Your side note on wave {wave}."'
                f'>{esc(note)}</textarea>{pics.row()}</div></section>')

    def replaced() -> str:
        was, _, why = head.get("replaces", "").partition(" · ")
        return f'<p class="replaces">This wave replaces wave {esc(was)}. {link(why)}</p>' if was else ""

    def rowed() -> str:
        found = rows(head)
        if not found:
            return ""
        return ('<section class="arow" id="t-row"><p class="k">For your advisor · '
                f'{"a launch row" if len(found) == 1 else f"{len(found)} launch rows"}</p>'
                + "".join(f'<pre class="pre">{esc(x)}</pre>' for x in found)
                + '<p class="d">Your advisor readies it on its launch page. Your press there launches it.</p></section>')

    def noting() -> str:
        return '<div class="gap"></div>' + tab(NOTE, "✉", "Your side note", "blue" if note else "grey",
                                                "blue" if waiting else "", " note")

    by = successor.driven(nn)
    tools = '<span class="group"><button id="send"></button></span>' if items else ""
    # Export, beside the wave's number: a link to the file 1100 answers, answer()'s.
    export = (f'<a class="btn wx" id="export" href="{serve.address("clarify", nn)}/wave-{wave}.html"'
              f' download="{saved(nn, wave)}" aria-label="Export"'
              f' title="Export the wave as one explanation document">{page.icon("download", 14)}</a>'
              if items else "")
    top = page.head("clarify", plans.label(nn), f"Wave {wave}{export}" if wave else "", tools,
                    band(by, successor.topics().get(nn, "")) if items else "")
    mine = (registry.entries().get(nn) or {}).get("session_id", "")
    def choice(o):
        return {"by": o["by"], "v": o["v"], "words": o["words"]}

    # The answers alone, as the page's own script reads them, and the key
    # Send names, so a page behind the file never sends. The same scripts
    # with no item at all, so a wave arriving reloads nothing.
    data = json.dumps({"wave": wave, "nn": nn, "sent": "", "key": key(nn), "note": note, "whole": bool(head.get("whole")),
                       "next": bool(coming),
                       "notes": [dict(choice(o), open=o["by"] in waiting) for o in side["opinions"]],
                       "items": [{**{k: it.get(k, "") for k in ("n", "agree", "feedback", "status", "kind")},
                                  "lean": hint(it, include_answered=True),
                                  "opinions": list(map(choice, it["opinions"]))}
                                 for it in items]}).replace("</", "<\\/")
    scripts = (page.TABS + page.ANYWHERE + page.ZOOM + page.COPY + page.SAVE
               + "".join(f'<script src="{live.src(s)}"></script>\n' for s in ("charts.js", "held-pictures.js", "clarify.js")))

    def cards():
        srcs = iter(sources(path))
        sections = "".join(card(it, next(srcs, "")) for it in items)
        return f'<div id="items">{replaced()}{proposals(side, True)}{sections}{rowed()}{noted()}</div>\n'

    def navigation():
        return f'<nav class="nums" id="index">{"".join(map(item_tab, items))}{noting()}</nav>\n'

    content = live.part("The items", cards) if items else page.blank("No items wait") + "\n"
    body = (live.watch(mine) + COPY_LOOK + table_look() + OWN_LOOK + content
            + f'<script type="application/json" id="wave">{data}</script>\n' + scripts)
    rail = top + (live.part("The rail", navigation) if items else "")
    return page.render(f"{nn}-clarify", [("", body)], rail, refresh=0)

def files(nn: str) -> list:
    out = registry.watched([nn])
    for n in registry.entries():
        own = registry.folder(n)
        out += [os.path.join(own, registry.RECORD), os.path.join(own, plans.PLAN), successor.path(n)]
    return out

# ---- the wave, exported ----------------------------------------------------------

def saved(nn: str, wave: int) -> str:
    name = named(nn)
    name = name[len(nn) + 1:] if name.startswith(f"{nn}-") else name
    rest = page.tool("explanation-page").slug(name) if name.strip() else ""
    return "-".join([nn] + ([rest] if rest else []) + ["wave", str(wave)]) + ".html"

def named(nn: str) -> str:
    mine = registry.entries().get(nn) or {}
    rec = registry.claude_records().get(mine.get("session_id")) or {}
    return rec.get("name") or mine.get("title", "")

# The case's parts, in the order the page draws them, each with its word.
CASE = (("out", "Leaves out"), ("today", "Today"), ("instead", "Instead"), ("from", "From"),
        ("after", "After"), ("sources", "Sources"))

def blocks(text: str) -> list:
    out, prev, inside = [], "", False
    for raw in text.split("\n"):
        s = raw.strip()
        if inside:
            out.append(s if s.startswith("```") else raw)
            inside = not s.startswith("```")
            prev = "fence" if inside else "pic"
            continue
        if not s:
            continue
        kind = ("fence" if s.startswith("```") else "row" if s.startswith("|")
                else "li" if re.match(r"[-*•]\s|\d+\.\s", s) else "figure" if FIGURE.fullmatch(s) else "p")
        glued = kind == prev and kind in ("row", "li") or kind == "figure" and prev in ("pic", "row")
        if out and not glued:
            out.append("")
        out.append(re.sub(r"^•\s*", "- ", s))
        inside, prev = kind == "fence", kind
    return out

def explained(nn: str, wave: int, head: dict, items: list) -> str:
    """Wave `wave` of session NN as an explanation document's Markdown, my answers and opinions left out."""
    name, count = named(nn), page.count(len(items), "item")
    span = f"items {items[0]['n']} to {items[-1]['n']}" if len(items) > 1 else f"item {items[0]['n']}"
    out = [f"# Session {nn} · Wave {wave} · {count}", "",
           f"Session {nn}{f', named {name},' if name and name != nn else ''} asks wave {wave}: {span}.", ""]
    def line(v, sep=" "):
        return sep.join(bullets(v))
    for it in items:
        rows = [("Question", it.get("question")),
                ("Kind", "Explaining: it shows what exists, and rules nothing." if it.get("kind") else ""),
                ("Phase 1", it.get("phase1"))]
        out += [f"## Item {it['n']}: {it['title']}", ""] + [f"- **{k}** — {line(v)}" for k, v in rows if v] + [""]
        for k in ("decision", "show"):
            out += blocks(it[k]) + [""] if it.get(k) else []
        if it.get("why"):
            reason, *facts = bullets(it["why"])
            out += ["### Why", "", reason, ""] + [f"- {x}" for x in facts] + ([""] if facts else [])
        if it.get("wrong"):
            out += ["### Wrong if", ""] + blocks(it["wrong"]) + [""]
        case = [(word, it[k]) for k, word in CASE if it.get(k)]
        plain = [(w, v) for w, v in case if "```" not in v and not re.search(r"^\s*\|", v, re.M)]
        if case:
            out += ["### The case", ""] + [f"- **{w}** — {line(v, ' · ' if w == 'Sources' else ' ')}"
                                           for w, v in plain] + [""]
            for w, v in case:
                out += [f"**{w}**", ""] + blocks(v) + [""] if (w, v) not in plain else []
    coming, _, pictured = head.get("next", "").partition("\n")
    if coming.strip():
        out += ["## What comes next", "", coming.strip(), ""] + blocks(pictured)
    return "\n".join(out).rstrip() + "\n"

def answer(nn: str, rest: str, query: str = ""):
    m = re.fullmatch(r"/wave-(\d+)\.html", rest or "")
    path = dict(waves(nn)).get(int(m.group(1))) if m else None
    if not path:
        return None
    wave = int(m.group(1))
    head, items = parse(Path(path).read_text())
    if not items:
        return None
    filename = saved(nn, wave)
    html = page.tool("explanation-page").exported(explained(nn, wave, head, items), filename[:-5])
    return (html.encode(), "text/html; charset=utf-8", 200, filename) if html else None

# The page's contract, lib/live.py's: its address, its draw, its files, its take.
LIVE = live.Page(serve.address("clarify", r"(\d{2})"), drawn, files=files, take=take)

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, epilog=USAGE, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("verb", choices=["wave", "answers", "close", "propose", "rule", "send", "fix", "row"])
    ap.add_argument("nn")
    ap.add_argument("--then", default="")
    ap.add_argument("--since", type=int, default=0)
    ap.add_argument("--chat", action="store_true")
    ap.add_argument("--answered", action="store_true")
    ap.add_argument("--item", default="")
    verdict = ap.add_mutually_exclusive_group()
    verdict.add_argument("--agree", action="store_const", const="agree", dest="verdict")
    verdict.add_argument("--feedback", action="store_const", const="feedback", dest="verdict")
    ap.add_argument("--note", action="store_true")
    ap.add_argument("--whole", action="store_true")
    ap.add_argument("--by", default="")
    ap.add_argument("--why", default="")
    ap.add_argument("--take", default="")
    ap.add_argument("--skip", default="")
    args = ap.parse_args()
    if args.note:
        args.item, args.verdict = NOTE, "feedback"
        if args.verb == "rule":
            args.by = args.take or args.skip
            require(signs(args.by) and not (args.take and args.skip),
                    "rule --note takes --take MM or --skip MM: the session whose side note it rules.")
            args.verdict = "take" if args.take else "skip"

    require(re.fullmatch(r"\d{2}", args.nn), f"{args.verb} takes a session number, like 07.")
    # tools/outside-ai.py names an outside AI's seat so. Its lock shuts another's wave, but not 1100, which saves it.
    seat = os.environ.get("LAYER_SESSION", "")
    if seat and args.nn != seat and args.verb != "answers":
        fail(f"Refused: you are session {seat}, and this is session {args.nn}'s wave. Nothing was saved. "
             f"Give me your words for it in chat.")
    nn = args.nn
    match args.verb:
        case "wave":
            write(nn, " ".join(args.then.split()))
        case "answers":
            answers(nn, args.since)
        case "close":
            close(nn, args.chat, args.why, args.answered)
        case "row":
            ride(nn)
        case "send":
            send(nn)
        case "fix":
            require(args.item, "fix takes --item N, and the item on stdin.")
            fix(nn, args.item)
        case "rule":
            require(args.item and args.verdict, "rule takes --item N, and --agree or --feedback.")
            rule(nn, args.item, args.verdict, args.by)
        case "propose":
            require(args.item and args.verdict and signs(args.by),
                    "propose takes --item N and --agree or --feedback, or --note, and --by MM, or an outside AI's name.")
            propose(nn, args.item, args.verdict, args.by, args.why, args.whole and args.note)

if __name__ == "__main__":
    main()
