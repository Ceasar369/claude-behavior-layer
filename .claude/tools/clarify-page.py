#!/usr/bin/env python3
"""clarify-page.py — the page 1100 draws for clarify-items, at /p/clarify/NN, and the wave file behind it.

Every item a wave shows is new, numbered in the order I read it, from one
count per session. A session never writes a wave file. It hands
this tool its items, and asks it for my answers.

  clarify-page.py wave    NN [--then "/clarify-items"]   the next wave, items on stdin
  clarify-page.py answers NN [--since K]                 my answers, then my side note or "none"
  clarify-page.py close   NN [--chat --why "…"|--answered]  the round, closed
  clarify-page.py row     NN                             a launch row for my advisor, one JSON line on stdin
  clarify-page.py propose NN --item N --agree|--feedback --by MM [--why "…"]
                                                         a session's opinion, under its item
  clarify-page.py propose NN --note --by MM [--why "…"]  a session's side note, on stdin
  clarify-page.py rule    NN --item N --agree|--feedback   my answer, given for me
  clarify-page.py rule    NN --note --take MM|--skip MM    session MM's proposed side note, ruled for me
  clarify-page.py send    NN                             Send, pressed for me
  clarify-page.py fix     NN --item N                    one unanswered item, replaced, on stdin

wave numbers each item and writes .claude/state/sessions/NN/waves/wave-N.md.
No server starts and no pane opens: 1100 hears the file, and shows the
page in the session's hub until the wave is sent. A session another
drives wears a band under the page's head naming its driver,
lib/successor.py's, and a partial drive's topic: its items off it are mine.
The session lays the same items
out in chat. An item opens with "## " and its title, which is the answer.
wave and fix refuse an item whose title, or any sentence, runs past ten
words, as hooks/turn-shape.py counts them, a Why past three facts or
naming none of my axes, and a table of steps: steps in order take a chart.
A session thinking a group of my flows, which `agenda.py now GROUP --by NN`
marks with thinks.json in its folder, has each ruling item refused without
its phase1: what a person sees change in Phase 1. It draws under the title.
A wave already written keeps drawing whatever it holds. A field's first line sits after its name,
and every further line is indented two spaces. No --then types
/clarify-items on Send. A wave never inherits another's.

My answers go into the wave, as each item's agree and feedback lines.
Every item shows, one under the other, a tall rectangle between each
two. A number on the left brings its item's top to the top. Each item
ends on one switch, Agree or Feedback, never both, as clarify-item-choice
g1 v1 locked it; no Agree sits on top. An explaining item, kind: explaining,
wears a book beside its number, and its Agree reads Understood; a wave
mixes it with ruling items. Agree shows the item agreed, its
box hidden, and moves on to the next open item. Feedback opens its box.
Anything I type there is my feedback, saved as I type, even words opening
with agreed. Each answer clears the other, here and in the wave file, and
words hidden by an Agree come back on Feedback while the page stays open.
The rail's outline follows the item whose box holds the cursor, else the
item at the top. On my Mac, Return in a box moves on to the next open
item. With all answered, Agree, Take it and Return move on to my side
note, open, and Return there sends. Shift+Return makes a new line. A
box is one line at rest, and grows with the text. On my Mac, a letter or
a paste anywhere on the page lands in the feedback box of the item at
the top, opening it, with no click, and so does one on 1100's home
around it. An item holding my answer shows it open. The
session writes a wave only once I am done with its page, so the two never
write one file at once. Send types the wave's then: line into the
session's pane, or /clarify-items when it has none, once and only once:
it claims the wave before typing, so a second Send types nothing, and a
line that never typed gives the claim back. The rail's last entry, ✉, opens one box for my
side note on the whole wave. It saves as I type, into the wave's note:
line, and Send types it after that line, on the same line. With no note,
Send types the line alone. A pane gone, or Claude gone from it, marks
nothing, and the page says so. A wave closed in chat never needs Send,
answered or not: close --chat marks it sent from chat, and types nothing.
It takes its reason, --why, or --answered when I answered it in chat, and
refuses neither. The next wave the session writes opens atop my page on
the wave it replaces, and why, unless I answered that one in chat. My
Decisions tab shows the reason on the closed wave.

Export, beside the wave's number, saves the wave as an explanation document,
for a reader outside: one HTML file, NN-name-wave-N.html, saved as the Explanation
tab's downloads save. It is a link, and 1100 answers the file, answer()'s:
explained() writes the wave as a document, and explanation-page.py's
exported() draws it headless. Its title names the session, the wave and its
count of items; each item is its own section, then what comes next. My
answers and the opinions stay behind. In my iPhone's home-screen app, iOS's
Share sheet takes it: page.SAVE. On a glass under 521px, the wave's number
hides, and Export with it.

A launch row a session addresses to my advisor, as a thinker's driver's,
rides the wave's own row: line, never my side note. The page shows it
apart, above my side note, taking no press, and Send never waits on it.
answers prints it, for my advisor to ready on its launch page.
open_wave() is the wave still open, for the hooks that warn of it:
hooks/wave-open.py on each message of mine, hooks/9-session-stop.py at a stop.

A fence in a field draws as itself. ```mermaid is a chart, in one standard,
its boxes and troubles as charts.js reads them:
the session tags a node :::you, :::session, :::done, :::today or
:::assumed, and the page adds the colours and the legend:
.claude/pages/scripts/charts.js. A chart sits under the decision,
drawn left to right, filling the item's width, and its strip zooms it,
fits it and flips it top to bottom. Its title, "Figure: …", the first line under its fence, sits
under it, centered; wave refuses a chart with none. Its bottom edge drags down, and the chart grows with it. A
scroll bar shows on each edge the chart runs past. The browser does all of it, so none costs a token. A table,
in a fence or loose among the lines, draws as rows and columns, lib/pictures.py's: its
first row the heading, its text wrapping in each cell, a `code span` kept
as code, its "Figure: …" centered under it. Too wide for its item, it
scrolls inside it, never the page. Any other fence is text. A folder tree's marked line, + new, ~ changes or - goes, wears
its change's colour, as lib/pictures.py draws it on every tab.

A session that gives me its opinion puts each verdict under its item,
with propose. A feedback's words come on stdin. An item holds one opinion
per session, eight at most: a session proposing again replaces its own,
and a ninth session is refused. The page shows them side by side, under a
count, 2 of 3 agree, each with one button, Take it. My advisor's, its
session seated as advisor-page.py's seated() reads it, comes first, across
the whole row, wearing the compass 1100 draws for my advisor; propose
marks it "as: advisor", so it keeps its place once the advisor stops. A
second advisor's, its name ending in -second-advisor, comes right after
it, marked "as: second advisor" and named so. One opinion alone
stands open; two or more fold to one line each, their verdict and Take
it, pressable folded or open. An agree presses Agree, a feedback writes
its words as my feedback, still mine to edit.
Either moves on, as Agree does. Send answers takes
an item's opinions only when they all say the same. It goes through 1100
while 1100 is up, so it lands between my keystrokes, never over them.
propose --note puts a session's side note in the ✉ entry the same way,
signed by its session. Its Take it adds the words under my side note's,
still mine to edit, so two notes taken both stay. Beside it, Skip leaves
one out. Send waits while a proposed note has neither press, as on an open
item: a side note is never skipped unseen. Send answers takes the note
its proposals all agree on, as it takes an item's. A proposal holding a
stopping word is refused, as lib/ending.py reads it: only /9-session-stop
and /reaper end its reader, and holding off is "Stay idle."

What comes next is never an item: it takes no agree and no number. A
session writes it above its wave's first item, as "next:", its line then
its picture. The side note's section opens on it, above the notes
proposed and my box, or reads "Nothing comes next."

rule and send are session-control's, for each session it drives.
clarify-items uses rule too, to mark on the page what I answered in chat. They go through 1100, as my
own clicks do.

A wave written by hand, the older way, still draws: its status, its case
and its split.

Nothing is stored here. Every request reads the folder. 1100 imports this
file for its LIVE, lib/live.py's: drawn(), files() and take(). Nothing
here runs a server.

The shell and the colours are shared. See .claude/lib/.
It keeps the page rules atop .claude/lib/page.py.
"""

import argparse
import contextlib
import fcntl
import functools
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import ending  # noqa: E402
import items as items_read  # noqa: E402
import live  # noqa: E402
import pictures  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import ports  # noqa: E402
import registry  # noqa: E402
import sentences  # noqa: E402
import serve  # noqa: E402
import successor  # noqa: E402
# The wave file's own reading and writing, lib/waves.py's. Each name stays
# this tool's too, for the files that read a wave through it.
from waves import GIVEN, NUMBERED, answered, dump, folder, newest, parse, typed, waves  # noqa: E402

# One refusal, switched: a proposal points nowhere outside itself.
REFUSALS_ON = True
# Words that point a proposal at something its reader never received.
POINTS = re.compile(r"\bsession \d+['’]s\b|\bas for\b|\bas above\b|\bsame as\b", re.I)
# The most words an item's title, or any of its sentences, holds, and the
# most a wave takes: room for a slip.
SHORT, HELD = 9, 12
# The most facts an item's Why lists under its reason.
FACTS = 3
# My five axes, one of which every Why names.
AXES = re.compile(r"\b(want|fast|slow|token|friendly|mistake)", re.I)


def fail(why: str) -> None:
    print(why, file=sys.stderr)
    sys.exit(1)


def untitled(it: dict) -> bool:
    """Whether a field of the item holds a picture, any fence, a chart, a
    table, a tree or text, with no "Figure: …" as the first line under it."""
    for k in GIVEN:
        ls = (it.get(k) or "").split("\n")
        i = 0
        while i < len(ls):
            if not ls[i].strip().startswith("```"):
                i += 1
                continue
            j = next((j for j in range(i + 1, len(ls)) if ls[j].strip().startswith("```")), len(ls))
            under = next((x.strip() for x in ls[j + 1:] if x.strip()), "")
            if not under.startswith("Figure:"):
                return True
            i = j + 1
    return False


def whole(it: dict) -> str:
    """An item's title as written: parse() split it at its first "·"."""
    return it["n"] if it["title"] == it["n"] else f"{it['n']} · {it['title']}"


# An explaining item's kind: it shows me what exists, and my answer on it reads Understood.
EXPLAINING = "explaining"


def thinks(nn: str) -> bool:
    """Whether session NN thinks a group of my flows: `agenda.py now --by NN` marked it."""
    return os.path.exists(os.path.join(registry.folder(nn), THINKS))


# The mark a group's thinker carries in its folder, written by `agenda.py now --by`.
THINKS = "thinks.json"


def unfit(it: dict, title: str, group: bool = False) -> str:
    """Why an item cannot go on a wave, or "". Its words count as hooks/turn-shape.py counts a turn's.
    On a group of my flows, a ruling item carries its phase1."""
    if not it.get("question"):
        return f"'{title}' needs a question."
    if group and not it.get("kind") and not (it.get("phase1") or "").strip():
        return (f"'{title}' is a ruling item of a group of my flows, and carries no phase1. "
                "Write phase1: what a person sees change in Phase 1. A case Phase 1 never meets "
                "takes my \"All Phase 2\" answer, without a wave.")
    if it.get("kind") and it["kind"] != EXPLAINING:
        return f"'{title}' has the kind '{it['kind']}'. The one kind is {EXPLAINING}; a ruling item carries none."
    if it.get("kind"):
        for k in ("why", "wrong", "instead"):
            if it.get(k):
                return (f"'{title}' is an explaining item, and carries a {k}. It rules nothing: "
                        "a choice of mine is its own ruling item, after it.")
    if untitled(it):
        return (f"'{title}' has a picture with no title. Its title, what it shows and how to read it, "
                "is the first line under its fence: Figure: …")
    if any(pictures.steps(rows) for k in GIVEN for _, _, rows in pictures.tables((it.get(k) or "").split("\n"))):
        return f"'{title}' has a table of steps. Steps in order take a chart, a `mermaid` fence opening `flowchart TB`."
    if (count := sentences.title_words(title)) > HELD:
        return f"'{title}' has a title of {count} words. The title is the answer: cut it to {SHORT} words or fewer."
    for k in ("question", "phase1", "decision", "why", "wrong", "out"):
        for line in sentences.prose(it.get(k) or ""):
            for shown, count in sentences.sentences(line):
                if count > HELD:
                    return (f"'{title}' has a sentence of {count} words in its {k}: \"{shown}\". "
                            f"Cut it to {SHORT} words or fewer. Never split it.")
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
    return ""


# An item's after names each item it sits after, then its need: what of
# it the item uses, the path both change, or my order naming no need.
NEED = r"item \d+ · (?:result: \S.*?|file: \S+|held by your word alone)"
AFTER = re.compile(rf"{NEED}(?:; {NEED})*")


def strays(words: str) -> str:
    """Why a proposal's words to send point outside themselves, or ""."""
    found = list(dict.fromkeys(m.group(0) for m in POINTS.finditer(words)))
    if not REFUSALS_ON or not found:
        return ""
    return (f"Its words point outside themselves: {', '.join(f'"{f}"' for f in found)}. "
            "Its reader sees only these words, so restate it whole, for this item alone.")


def fix(nn: str, item: str) -> None:
    """One item of the wave still waiting on me, replaced under its own
    number, from the one item on stdin. An item holding my answer stays."""
    _, got = parse(sys.stdin.read())
    if len(got) != 1:
        fail("fix takes one item on stdin, opening with '## ' and its title.")
    if why := unfit(got[0], whole(got[0]), thinks(nn)):
        fail(why)
    said = through(nn, {"act": "fix", "n": item, "text": dump(0, {}, got)})
    if said:
        fail(said)
    print(f"Item {item} fixed.")


def write(nn: str, then_line: str) -> None:
    """The next wave, from the items on stdin. It refuses what it cannot number."""
    text = sys.stdin.read()
    wave, _, was, _ = newest(nn)
    if wave and not was.get("closed"):
        fail(f"Wave {wave} is still open. Fold it and close it first.")
    itemed = False
    for line in text.splitlines():
        itemed = itemed or line.startswith("## ")
        key, sep, _ = line.partition(":")
        # What comes next opens the wave, above its first item: "next: …".
        if (sep and line[:1].isalpha() and not line.startswith("## ")
                and key.strip().lower() not in (GIVEN if itemed else GIVEN + ("next",))):
            fail(f"'{key.strip()}' is no field. The fields: {', '.join(GIVEN)}.")
    top, items = parse(text)
    coming = top.get("next", "")
    # What comes next is my side note's, never an item: it takes no agree and
    # no number. A last item still asking it, the older way, moves there.
    if items and items[-1].get("question", "").strip() == NEXT:
        last = items.pop()
        if why := unfit(last, whole(last)):
            fail(why)
        coming = coming or "\n".join(x for x in (whole(last), last.get("show", "")) if x)
    if coming.split("\n")[0].strip(" .").lower() == "nothing":
        coming = ""
    if not items:
        fail("No item came in. Each opens with '## ' and its title.")
    # Five at most. The rest wait for the next wave.
    if len(items) > 5:
        fail(f"{len(items)} items came in. A wave holds five, then my side note. The rest wait.")
    used = [int(n) for _, path in waves(nn)
            for n in NUMBERED.findall(open(path).read())]
    first = max(used, default=0) + 1
    group = thinks(nn)
    for i, it in enumerate(items):
        title = whole(it)
        if why := unfit(it, title, group):
            fail(why)
        it["n"], it["title"] = str(first + i), title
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
    """My answers, one line an item, and my feedback whole.

    The newest wave alone, or every wave from `since` on.
    """
    found = waves(nn)
    if not found:
        print("No wave yet.")
        return
    for wave, path in [w for w in found if w[0] >= since] if since else found[-1:]:
        with open(path) as f:
            head, items = parse(f.read())
        state = "closed" if head.get("closed") else "sent" if head.get("sent") else "waiting on you"
        print(f"Wave {wave} · {state}")
        said(items)
        noted(head)
        for line in rows(head):
            print(f"Driver's row, for your advisor: {line}")


def rows(head: dict) -> list:
    """Each launch row the wave addresses to my advisor, one JSON line each."""
    return [x for x in head.get("row", "").split("\n") if x.strip()]


def ride(nn: str) -> None:
    """A launch row, one JSON object on one line on stdin, onto the open
    wave's own line for my advisor: never my side note, and Send never
    waits on it. The same row twice is kept once."""
    line = sys.stdin.read().strip()
    try:
        ok = "\n" not in line and isinstance(json.loads(line), dict)
    except ValueError:
        ok = False
    if not ok:
        fail("A driver's row is one JSON object, on one line, on stdin. Nothing was saved.")
    wave, _, head, _ = newest(nn)
    if not wave or head.get("sent"):
        fail(f"Session {nn} has no wave waiting on me.")
    if refused := through(nn, {"act": "row", "text": line}):
        fail(refused)
    print("Driver's row written, for your advisor.")


def noted(head: dict) -> None:
    """My side note, said every time: its lines, or that there is none."""
    note = head.get("note", "")
    print("Side note:" if note else "Side note: none.")
    for line in note.split("\n") if note else []:
        print(f"  {line}")


def said(items: list) -> None:
    for it in items:
        fb = it.get("feedback", "")
        word = ("agreed, and feedback:" if fb and it.get("agree") == "yes"
                else "feedback:" if fb
                else "agreed" if answered(it) else "unanswered")
        print(f"{it['n']} · {word}")
        for line in fb.split("\n") if fb else []:
            print(f"  {line}")


def close(nn: str, chat: bool = False, why: str = "", answered: bool = False) -> None:
    """The one line a sent wave takes after Send. A wave closed in chat,
    answered, moved on from or pulled back, takes --chat, and lines more:
    sent from chat, and its reason. Answered there, it replaces nothing.
    Nothing is typed."""
    wave, path, head, items = newest(nn)
    if not wave or not (head.get("sent") or chat):
        fail("No sent wave to close. One closed in chat takes --chat.")
    unsent = not head.get("sent")
    why = " ".join(why.split()) or (ANSWERED if answered else "")
    if unsent and not head.get("closed") and not why:
        fail('A wave closed from chat takes its reason: --why "…", in one line. '
             "Answered in chat, it takes --answered instead. Nothing was closed.")
    if not head.get("closed"):
        # Lines in, and nothing else touched. A sent wave is my record.
        with open(path) as f:
            lines = f.read().split("\n")
        at = next(i for i, line in enumerate(lines) if line.startswith("sent:"))
        if unsent:
            lines[at] = "sent: chat"
        lines[at + 1:at + 1] = ["closed: yes"] + ([f"reason: {why}"] + (["answered: yes"] if answered else [])
                                                  if unsent else [])
        registry.rewrite(path, "\n".join(lines))
    agreed = sum(1 for it in items if it.get("agree") == "yes")
    print(f"Wave {wave} closed{' from chat' if unsent else ''}: {agreed} of {len(items)} agreed.")


def propose(nn: str, item: str, verdict: str, by: str, why: str) -> None:
    """A session's verdict on one item, under it on the page, beside the
    other sessions'. Its own earlier verdict there is replaced. Item "note"
    is my side note: its proposal is a feedback, its words the note."""
    words = sys.stdin.read().strip() if verdict == "feedback" else ""
    if verdict == "feedback" and not words:
        fail("A feedback proposal takes its words on stdin.")
    if refused := strays(words):
        fail(refused)
    if found := ending.refused(f"{words}\n{why}"):
        fail(ending.refusal(found))
    wave, _, head, items = newest(nn)
    if not wave or head.get("sent"):
        fail(f"Session {nn} has no wave waiting on me.")
    if item != NOTE and not any(it["n"] == item for it in items):
        fail(f"Wave {wave} has no item {item}.")
    text = "\n".join([verdict, f"by: {by}"] + ([f"as: {role(by)}"] if role(by) else [])
                     + ([f"why: {' '.join(why.split())}"] if why.strip() else [])
                     # A blank line is ">" alone, as the wave file keeps it.
                     + ([f"> {w}".rstrip() for w in words.split("\n")] if words else []))
    refused = through(nn, {"act": "propose", "n": item, "text": text}, 10)
    if refused:
        fail(refused)
    _, _, head, items = newest(nn)
    if not any(o["text"] == text for o in opinions(head if item == NOTE else next(it for it in items if it["n"] == item))):
        fail(f"{'The side note' if item == NOTE else f'Item {item}'}'s proposal did not land.")
    print("Side note proposed." if item == NOTE else f"Item {item}: {verdict} proposed.")


def through(nn: str, form: dict, timeout: float = 45) -> str:
    """One answer posted to a session's page, as my own click posts it.
    What the page refused, in its own sentence, or nothing.

    It goes through 1100 while 1100 is up, so it lands between my
    keystrokes, never over them, and Send types from there. With 1100
    down, it is taken here.
    """
    if not ports.answering(serve.PORT):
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


def rule(nn: str, item: str, verdict: str, by: str = "") -> None:
    """My agree or my feedback on one item, given for me by a controlling
    session, or by clarify-items from my chat. It replaces a draft of mine
    on the page: an agree clears its feedback, a feedback its agree. On my
    side note, it takes or skips the note session BY proposed."""
    words = sys.stdin.read().strip() if verdict == "feedback" else ""
    if verdict == "feedback" and not words:
        fail("Feedback takes its words on stdin.")
    wave, _, head, items = newest(nn)
    if not wave or head.get("sent"):
        fail(f"Session {nn} has no wave waiting on me.")
    if item == NOTE:
        # One proposed side note, ruled as an item is: taken, or skipped.
        if refused := through(nn, {"act": verdict, "by": by}):
            fail(refused)
        print(f"Side note from session {by}: {'taken' if verdict == 'take' else 'skipped'}.")
        return
    it = next((i for i in items if i["n"] == item), None)
    if it is None:
        fail(f"Wave {wave} has no item {item}.")
    if verdict == "agree":
        if it.get("feedback"):
            through(nn, {"act": "feedback", "n": item, "text": ""})
        through(nn, {"act": "agree", "n": item, "on": "yes"})
    if verdict == "feedback":
        if it.get("agree") == "yes":
            through(nn, {"act": "agree", "n": item, "on": ""})
        through(nn, {"act": "feedback", "n": item, "text": words})
    print(f"Item {item}: {verdict}.")


def send(nn: str) -> None:
    """Send, pressed for me. It refuses while an item is unanswered, and
    says so when the session's pane is gone, or Claude is gone from it."""
    wave, _, head, items = newest(nn)
    if not wave or head.get("sent"):
        fail(f"Session {nn} has no wave waiting on me.")
    left = [it["n"] for it in items if not answered(it)]
    if left:
        fail(f"Wave {wave} still waits on item {', '.join(left)}.")
    if waiting := pending(head):
        fail(f"Wave {wave} still waits on a side note proposed by session "
             f"{', '.join(o['by'] for o in waiting)}: rule NN --note --take MM, or --skip MM.")
    why = through(nn, {"act": "send"})
    if why:
        fail(f"Wave {wave} was not sent. {why}")
    print(f"Wave {wave} sent. {typed(newest(nn)[2])} typed into session {nn}'s pane.")


# A wave's sent line while its Send types: claimed, not yet typed.
TYPING = "typing"


@contextlib.contextmanager
def one_send(path: str):
    """One Send at a time on a wave's folder, in 1100 or a tool run alone.
    The lock file sits beside the waves, since each write swaps the wave's own."""
    fd = os.open(os.path.join(os.path.dirname(path), ".send.lock"), os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def claim(nn: str, path: str, wave: int):
    """Session NN's wave, read again and marked typing, as its head, or
    None once it is sent already, or no longer the newest."""
    with one_send(path):
        now, where, head, items = newest(nn)
        if now != wave or head.get("sent"):
            return None
        head["sent"] = TYPING
        registry.rewrite(where, dump(now, head, items))
        return head


def one(form: dict, name: str) -> str:
    return (form.get(name) or [""])[0]


def take(nn: str, form: dict) -> str:
    """One answer, as I give it. A sent wave is closed, and takes nothing more.

    Send claims the wave, then types. A second Send finds it sent. A pane
    gone, or Claude gone from it, gives the claim back, and the page is
    told why. The typing runs off 1100's draw queue, serve.Typing's; its
    checks, and the sent line it earns, stay on it.
    """
    wave, path, head, items = newest(nn)
    act = one(form, "act")
    nothing = "Nothing was typed." if act == "send" else "Nothing was saved."
    if not wave or head.get("sent"):
        return f"Session {nn} has no wave waiting on you. {nothing}"
    if act == "send":
        if not items:
            return f"Wave {wave} holds no items. Nothing was typed."
        left = [it["n"] for it in items if not answered(it)]
        if left:
            return f"Wave {wave} still waits on item {', '.join(left)}. Nothing was typed."
        # A side note proposed waits as an item does: never skipped unseen.
        if waiting := pending(head):
            return (f"Wave {wave} still waits on a side note proposed by session "
                    f"{', '.join(o['by'] for o in waiting)}: take it, or skip it. Nothing was typed.")
        # A page behind the file never sends what it no longer shows.
        if one(form, "worn") and one(form, "worn") != key(nn):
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
            return f"Session {nn} has no wave waiting on you. {nothing}"
        line = typed(claimed)

        def say() -> str:
            return "" if panes.say(pane, line, clear=True) else page.gone(nn)

        def sent(said: str) -> str:
            # Typed, the claim becomes sent. Never typed, it is given back,
            # so the wave can be sent again.
            with one_send(path):
                now, where, top, rest = newest(nn)
                if now == wave and top.get("sent") == TYPING:
                    top["sent"] = "" if said else "yes"
                    registry.rewrite(where, dump(now, top, rest))
            return said
        return serve.Typing(say, sent)
    if act == "note":
        text = one(form, "text").replace("\r\n", "\n").strip("\n")
        head["note"] = "\n".join(line.rstrip() for line in text.split("\n"))
        registry.rewrite(path, dump(wave, head, items))
        return ""
    if act in ("take", "skip"):
        # One proposed side note, taken under my words or skipped, by its session.
        by = one(form, "by")
        p = next((o for o in opinions(head) if o["by"] == by), None)
        if p is None:
            return f"Wave {wave} holds no side note from session {by or 'unnamed'}. Nothing was saved."
        if act == "skip":
            head["skipped"] = " ".join(sorted({*head.get("skipped", "").split(), by}))
        elif p["words"].strip() not in head.get("note", ""):
            head["note"] = "\n".join(x for x in (head.get("note", ""), p["words"].strip()) if x)
        registry.rewrite(path, dump(wave, head, items))
        return ""
    if act == "row":
        # A launch row for my advisor, on the wave's own line, kept once.
        line = one(form, "text").strip()
        if line and line not in rows(head):
            head["row"] = "\n".join(rows(head) + [line])
            registry.rewrite(path, dump(wave, head, items))
        return ""
    if act not in ("agree", "feedback", "propose", "fix"):
        return "This page takes no such press. Nothing was saved."
    # A note proposed sits on the head, as an item's opinions sit on it.
    it = head if act == "propose" and one(form, "n") == NOTE else \
        next((i for i in items if i["n"] == one(form, "n")), None)
    if it is None:
        return f"Wave {wave} has no item {one(form, 'n') or 'unnamed'}. Nothing was saved."
    if act == "fix":
        if answered(it) or it.get("feedback") or it.get("proposed"):
            return f"Item {it['n']} holds an answer. Nothing was changed."
        _, got = parse(one(form, "text"))
        if len(got) != 1:
            return "A fix takes one item. Nothing was changed."
        new = got[0]
        new["n"], new["title"] = it["n"], whole(new)
        items[items.index(it)] = new
        registry.rewrite(path, dump(wave, head, items))
        return ""
    if act == "agree":
        # An agreement from a wave written by hand never undoes by a
        # click. Only feedback reopens it.
        if it.get("status") == "agreed":
            return ""
        # The press says what it means, agreed or not. A toggle, on a
        # page drawn before a controller answered, would undo its answer.
        # An agree and a feedback never stand together: each clears the other.
        it["agree"] = "yes" if one(form, "on") == "yes" else ""
        if it["agree"]:
            it["feedback"] = ""
    elif act == "feedback":
        text = one(form, "text").replace("\r\n", "\n").strip("\n")
        it["feedback"] = "\n".join(line.rstrip() for line in text.split("\n"))
        if it["feedback"]:
            it["agree"] = ""
    else:
        new = opinions({"proposed": one(form, "text").replace("\r\n", "\n").strip()})
        if len(new) != 1:
            return "A proposal takes one verdict. Nothing was saved."
        if it is head and (new[0]["v"] != "feedback" or not new[0]["words"].strip()):
            return "A side note proposed takes its words. Nothing was saved."
        held = opinions(it)
        others = [o for o in held if o["by"] != new[0]["by"]]
        if len(others) >= CAP:
            what = "The side note" if it is head else f"Item {it['n']}"
            return (f"{what} holds {CAP} opinions already, from sessions "
                    f"{', '.join(o['by'] for o in others)}. Nothing was saved.")
        # Its own earlier opinion is replaced where it stood, so none moves.
        mine = next((i for i, o in enumerate(held) if o["by"] == new[0]["by"]), len(held))
        held[mine:mine + 1] = new
        it["proposed"] = "\n".join(o["text"] for o in held)
        if it is head:
            # A session proposing again is heard again: its skip is lifted.
            head["skipped"] = " ".join(b for b in head.get("skipped", "").split() if b != new[0]["by"])
    # Swapped in whole, so no reader ever meets half a wave.
    registry.rewrite(path, dump(wave, head, items))
    return ""


# The feedback a team lead gives an item my rulings cannot answer, word for
# word, as session-control Step 2 holds it. It passes the item to me, and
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
VERDICT = re.compile(r"^(agree|feedback)\s*$", re.I)


# The role an opinion names when my advisor gave it: its "as:" line.
ADVISOR = "advisor"
# The role it names when a second advisor gave it.
SECOND = "second advisor"


def role(by: str) -> str:
    """The role session BY advises me in, as advisor-page.py reads its name:
    ADVISOR, SECOND, or none."""
    title = (registry.entries().get(by) or {}).get("title", "")
    advisor = page.tool("advisor-page")
    return SECOND if advisor.second(title) else ADVISOR if advisor.seated(title) else ""


def opinions(it: dict) -> list:
    """An item's opinions, one per session, in the order they came. Each
    is its verdict, who gave it, why, its words as Take it writes them, and
    its own lines in the wave. An opinion opens on its verdict alone; its
    "by:", "why:" and "> " lines follow."""
    blocks = []
    for line in str(it.get("proposed") or "").split("\n"):
        if VERDICT.match(line) or not blocks:
            blocks.append([])
        blocks[-1].append(line)
    out = []
    for first, *rest in (b for b in blocks if "".join(b).strip()):
        field = lambda k: " ".join(line[len(k) + 1:].strip() for line in rest if line.startswith(k + ":"))
        # Its kept mark first, so it keeps its place once its session stops.
        held = field("as") if field("as") in (ADVISOR, SECOND) else role(field("by"))
        out.append({"v": first.strip().lower(), "by": field("by"), "why": field("why"),
                    "advisor": bool(held), "second": held == SECOND,
                    "words": "\n".join(re.sub(r"^>\s?", "", line) for line in rest if line.startswith(">")),
                    "text": "\n".join([first, *rest])})
    return out


def suggested(it: dict) -> tuple:
    """What an item's opinions say together, as (verdict, words), as Send
    answers takes it: the one answer they all give, its words as one line,
    or ("", "") when they differ or there are none."""
    said = {(o["v"], " ".join(o["words"].split())) for o in opinions(it)}
    return said.pop() if len(said) == 1 else ("", "")


def proposes(it: dict) -> bool:
    """Whether an item's proposal answers it, once taken. Moving it to chat answers nothing."""
    verdict, words = suggested(it)
    return verdict == "agree" or verdict == "feedback" and bool(words) and words != MOVED


def pending(head: dict) -> list:
    """Each side note proposed that still holds Send, as an open item does.
    My side note is answered once it holds any words, taken or typed: one
    note taken never leaves another waiting. Left empty, it waits until
    each proposed note is skipped. With none proposed, an empty one sends."""
    if head.get("note", "").strip():
        return []
    skipped = head.get("skipped", "").split()
    return [o for o in opinions(head) if o["by"] not in skipped]


def agreed_note(head: dict) -> str:
    """The one side note every pending proposal gives, as Send answers
    takes it, or "" when they differ or none waits."""
    said = {" ".join(o["words"].split()) for o in pending(head)}
    return said.pop() if len(said) == 1 else ""


def ready(nn: str) -> bool:
    """Whether session NN's wave waiting on me can be sent as a whole: every
    item answered, or holding a proposal that answers it, and my side note
    the same: no note waiting, or every one saying the same. Items I answered
    by hand count too, so a wave I filled myself still sends."""
    wave, _, head, items = newest(nn)
    return bool(wave and not head.get("sent") and items
                and all(answered(it) or proposes(it) for it in items)
                and (not pending(head) or agreed_note(head)))


def take_all(nn: str) -> str:
    """Send answers, pressed: each open item takes its proposal, as Take it
    does, and my side note the one its proposals agree on, then Send is
    pressed, as if I had clicked each button. A wave with an item that has
    neither an answer nor a proposal, or side notes that differ, takes nothing."""
    wave, _, head, items = newest(nn)
    if not wave or head.get("sent"):
        return f"Session {nn} has no wave waiting on you. Nothing was sent."
    if not ready(nn):
        return (f"Wave {wave} has an item with no answer and no proposal, "
                "or side notes proposed that differ. Nothing was sent.")
    for it in items:
        if not answered(it):
            verdict, words = suggested(it)
            form = ({"act": "agree", "n": it["n"], "on": "yes"} if verdict == "agree"
                    else {"act": "feedback", "n": it["n"], "text": words})
            take(nn, {key: [value] for key, value in form.items()})
    for o in pending(head)[:1]:
        take(nn, {"act": ["take"], "by": [o["by"]]})
    return take(nn, {"act": ["send"]})


def key(nn: str) -> str:
    """The wave as it stands: sent or closed, every item's answer and
    proposal, my side note and the notes proposed, and who drives the session. Send wears it, so
    a page behind the file never sends."""
    wave, _, head, items = newest(nn)
    given = hashlib.sha1(("".join(f"{it.get('agree', '')}\n{it.get('feedback', '')}\n{it.get('proposed', '')}\n"
                                  for it in items) + head.get("note", "") + "\n" + head.get("proposed", "")
                          + "\n" + head.get("skipped", "")).encode()).hexdigest()[:12]
    return (f"{wave}:{head.get('sent', '')}:{head.get('closed', '')}:{given}:{successor.driven(nn)}"
            f":{successor.topics().get(nn, '')}")


def band(by: str, topic: str) -> str:
    """The band under the top rail of a session another drives: its driver,
    and a partial drive's topic, whose items off it are mine."""
    if not by:
        return ""
    return f"{by} drives this session on {topic}. Items off it are yours." if topic \
        else f"{by} drives this session, and answers this wave."


# ---- the page ------------------------------------------------------------------
#
# 1100 draws every item itself, so a change lands part by part:
# lib/live.py. The page's own script,
# .claude/pages/scripts/clarify.js, then only moves about the page, saves my words
# and sends each press. It draws what the browser alone can: the charts,
# .claude/pages/scripts/charts.js's.

FENCE = re.compile(r"```(\w*)", re.A)
# The tree standard: a marker says what changes, after the name, past two
# spaces, or first on the line, as a diff puts it. An unmarked line dims.
# The one question a wave's last item always asks.
NEXT = "What do we explore next?"
FIGURE = re.compile(r"\s*Figure:\s*(.*)")
# A tree's legend: each mark, the class lib/pictures.py draws it with, its word.
TREE_MARKS = {"+": ("add", "New"), "~": ("chg", "Changes"), "-": ("del", "Goes")}


def tabled(kind: str, text: str) -> list:
    """One part of a field, as fences() split it, with each table its own
    part, kind "table": a fence holding a table and nothing else, or a
    table loose among the lines. A chart, or a fence holding anything
    else, stays as it was."""
    lines = text.split("\n")
    found = pictures.tables(lines) if kind != "mermaid" else []
    if kind:
        whole = len(found) == 1 and not "".join(lines[:found[0][0]] + lines[found[0][1]:]).strip()
        return [["table", text] if whole else [kind, text]]
    out, at = [], 0
    for first, end, _ in found:
        out += ([["", "\n".join(lines[at:first])]] if first > at else []) + [["table", "\n".join(lines[first:end])]]
        at = end
    return out + ([["", "\n".join(lines[at:])]] if at < len(lines) or not out else [])


def colour(it: dict) -> str:
    """An item's colour, per wave. Red: feedback given, and it always wins.
    Green: agreed. Grey: unanswered."""
    return "red" if it.get("feedback") else "green" if answered(it) else "grey"


def hint(it: dict) -> str:
    """The outline opinions give a number still grey: green when they all
    agree, red otherwise."""
    if not it.get("proposed") or colour(it) != "grey":
        return ""
    return "green" if suggested(it)[0] == "agree" else "red"


def sources(path: str) -> list:
    """Each item's lines in its wave file, as written, in order: from its
    "## " line, as parse() splits items, to its last line before the next,
    its trailing blank lines left out."""
    if not path:
        return []
    with open(path) as f:
        lines = f.read().split("\n")
    out = []
    for line in lines:
        if line.startswith("## "):
            out.append([line])
        elif out:
            out[-1].append(line)
    return ["\n".join(ls).rstrip("\n") for ls in out]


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


def drawn(nn: str) -> str:
    """Session NN's open wave, every item drawn. Its answers, and nothing
    else, go as data beside them, for the page's own script. A sent wave is
    the Decisions tab's, decisions-page.py's: with none open, it draws as
    with no wave."""
    wave, path, head, items = newest(nn)
    if head.get("sent"):
        wave, path, head, items = 0, "", {}, []
    known = {it["n"] for it in items}
    esc = page.esc

    def go(n, text=None) -> str:
        return f'<a class="link" data-go="{n}">{text or n}</a>' if str(n) in known else str(text or n)

    def named(m) -> str:
        """One "item 3" is a link whole. A list or range, as lib/items.py reads it,
        links every item it names: "items 3 to 5" reads "items 3, 4, 5"."""
        nums = items_read.numbers(m.group(1))
        if len(nums) == 1:
            return go(nums[0], m.group(0))
        return m.group(0)[:m.start(1) - m.start()] + (
            ", ".join(go(n) for n in nums) if re.search(r"to|–|-", m.group(1))
            else re.sub(r"\d+", lambda d: go(d.group(0)), m.group(1)))

    def link(s) -> str:
        """Words, with each item named, alone, in a list or in a range, a link to
        that item when this wave holds it."""
        return items_read.NAMED.sub(named, esc(s))

    lines = lambda s: [x.strip() for x in str(s or "").split("\n") if x.strip()]
    bullets = lambda s: [re.sub(r"^[-•]\s*", "", x) for x in lines(s)]
    ul = lambda found, cls="": f'<ul class="b {cls}">{"".join(f"<li>{x}</li>" for x in found)}</ul>' if found else ""

    def fences(s) -> list:
        """A field as lines, and fences: each (kind, text), kind "" for lines."""
        out, buf, kind = [], [], None
        for line in str(s or "").split("\n"):
            m = FENCE.fullmatch(line.strip())
            if m and kind is None:
                if buf:
                    out.append(["", "\n".join(buf)])
                buf, kind = [], m.group(1) or "text"
            elif m:
                out.append([kind, "\n".join(buf)])
                buf, kind = [], None
            else:
                buf.append(line)
        if buf:
            out.append([kind or "", "\n".join(buf)])
        out = [part for k, t in out for part in tabled(k, t)]
        # A picture's title is the first line under its fence, or its table: Figure: …
        for i, x in enumerate(out):
            x.append("")
            if x[0] and i + 1 < len(out) and not out[i + 1][0]:
                under = out[i + 1][1].split("\n")
                at = next((j for j, line in enumerate(under) if line.strip()), -1)
                m = FIGURE.fullmatch(under[at]) if at >= 0 else None
                if m:
                    x[2] = m.group(1)
                    del under[at]
                    out[i + 1][1] = "\n".join(under)
        return out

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

    def block(kind: str, text: str, title: str) -> str:
        drawn = (f'<pre class="mmd">{esc(text)}</pre>' if kind == "mermaid"
                 else pictures.table(pictures.tables(text.split("\n"))[0][2], link) if kind == "table"
                 else tree(text))
        return f'<figure class="cfig">{drawn}<figcaption>{link(title)}</figcaption></figure>' if title else drawn

    para = lambda s: "".join(block(k, t, title) if k else "".join(f"<p>{link(y)}</p>" for y in lines(t))
                             for k, t, title in fences(s))
    listed = lambda s: "".join(block(k, t, title) if k else ul([link(x) for x in bullets(t)])
                               for k, t, title in fences(s))

    def proposal(it: dict, p: dict, alone: bool) -> str:
        """One session's opinion, its box in the grid: its verdict and Take
        it, its why and words under them. Alone on its item, it stands open;
        beside others, it folds to its verdict and Take it."""
        agree = p["v"] == "agree"
        mine, theirs = (it.get("feedback") or "").strip(), p["words"].strip()
        # A side note takes several notes, one under another.
        taken = it.get("agree") == "yes" if agree else theirs in mine if it["n"] == NOTE else mine == theirs
        who = f'Session {esc(p["by"])}' if p["by"] else "A session"
        # My advisor's opinion wears the compass 1100 draws for my advisor.
        if p["advisor"]:
            who = (page.icon("advisor", 14)
                   + f"My {'second ' if p['second'] else ''}advisor, session {esc(p['by'])}")
        body = ((f'<p class="pw">{link(p["why"])}</p>' if p["why"] else "")
                + (f'<blockquote class="pq">{esc(p["words"])}</blockquote>' if p["words"] else ""))
        verdict = "Agree" if agree else "Side note" if it["n"] == NOTE else "Feedback"
        head = (f'<span class="pv">{who} proposes · {verdict}</span>'
                f'<button class="take" data-take="{esc(it["n"])}" data-by="{esc(p["by"])}"'
                f'{" disabled" if taken else ""}>'
                + ("✓ Taken" if taken else "Take it · Agree" if agree
                   else "Take it · into your side note" if it["n"] == NOTE else "Take it · into the feedback box")
                + "</button>")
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

    def proposals(it: dict) -> str:
        """Every session's opinion, under the decision and above its why:
        how many agree, how many of the item's places are taken, then my
        advisor's, across the whole row, a second advisor's after it, then
        each other opinion side by side."""
        # My advisor's first, then each session's in its number's order: never 04 before 03.
        ops = sorted(opinions(it), key=lambda o: (not o["advisor"], o["second"], o["by"]))
        if not ops:
            return ""
        agree = sum(o["v"] == "agree" for o in ops)
        count = (f"{len(ops)} note{'s' if len(ops) > 1 else ''} proposed" if it["n"] == NOTE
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
        """One small grey part: its label, then its lines."""
        return f'<div class="small"><span class="k">{word}</span><div>{inner}</div></div>'

    # A part's lines, one sentence a line, each its own paragraph, or its fences drawn.
    sentenced = lambda s: "".join(block(k, t, title) if k else "".join(
        f"<p>{link(x)}</p>" for y in bullets(t) for x, _ in sentences.sentences(y)) for k, t, title in fences(s))

    def card(it: dict, src: str) -> str:
        """One item: its Copy, at its right, given `src`, its lines in the
        wave file as written: copied() takes them from the hidden .txt beside
        it. Then its number, in its colour, and the question, then the
        title, which is the answer, then the decision, a team lead's
        proposal, the picture, Why and Wrong if. Leaves out, Today, Instead,
        From, After and Sources fold under one closed line, The case. A wave
        written by hand adds its split and its own case. A part with nothing
        in it never shows. Its feedback box closes it."""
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
        case = "".join(small(word, sentenced(it[k])) for k, word in (
            ("out", "Leaves out"), ("today", "Today"), ("instead", "Instead"), ("from", "From"), ("after", "After"))
            if it.get(k))
        if it.get("sources"):
            case += small("Sources", "".join(f"<p>{esc(x)}</p>" for x in bullets(it["sources"])))
        if case:
            s += f'<details class="case"><summary>The case</summary>{case}</details>'
        # Its foot: one switch, Agree or Feedback, never both. Feedback opens
        # the box; feedback given wins over an agree a wave carries from
        # before. The box's words are 1100's own, so the page keeps mine
        # until they land.
        mode = "feedback" if it.get("feedback") else "agree" if answered(it) else ""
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
                f'>{esc(it.get("feedback", ""))}</textarea>'
                '<p class="also" hidden>Opens with agreed, so it goes as feedback. Every word you added is read.</p>'
                '</div></div></section>')

    def tab(it: dict) -> str:
        c, h, n = colour(it), hint(it), esc(it["n"])
        return (f'<div class="tab{" g" if c == "grey" else ""}{" hint" if h else ""}" id="r-{n}" data-k="{n}" '
                f'style="--c:var(--{c});--h:var(--{h or c})" '
                f'title="{esc(it.get("question") or it.get("title", ""))}">{n}</div>')

    note = head.get("note", "")
    # The side note, as proposals() reads an item: my words its feedback.
    side = {"n": NOTE, "feedback": note, "proposed": head.get("proposed", "")}
    offered = bool(opinions(side))
    skips = head.get("skipped", "").split()
    waiting = {o["by"] for o in pending(head)}
    # What comes after this wave: its line, then its picture.
    coming, _, pictured = head.get("next", "").partition("\n")

    def noted() -> str:
        """My one side note on the whole wave, after the last item. It opens
        on what comes next, which takes no agree, then the notes sessions
        propose for it, then my box. Shut until its rail entry opens it, or
        while it holds words, a proposal, or something coming next."""
        return (f'<section class="item note{"" if note or offered or coming else " shut"}" id="t-note" style="--c:var(--blue)">'
                f'<h1 class="q"><span class="chip">✉</span>Your side note</h1>'
                f'<p class="ask">What comes next</p><p class="dec">{link(coming or "Nothing comes next.")}</p>'
                + (para(pictured) if pictured else "")
                + '<p class="dec">One note on the whole wave. Send types it after your verdicts, in the same message.</p>'
                + proposals(side) + '<div class="fbx"><div class="lab"><span>Your side note</span><span class="st"></span></div>'
                # Named for its wave: words this device keeps for one wave's
                # note never fill the next wave's box.
                f'<textarea id="fb-note-{wave}" data-n="note" placeholder="Your side note on wave {wave}."'
                f'>{esc(note)}</textarea></div></section>')

    def replaced() -> str:
        """Atop my page: the wave this one replaces, and why."""
        was, _, why = head.get("replaces", "").partition(" · ")
        return f'<p class="replaces">This wave replaces wave {esc(was)}. {link(why)}</p>' if was else ""

    def rowed() -> str:
        """Each launch row this wave addresses to my advisor, apart from my
        side note: nothing here takes a press, and Send never waits on it."""
        found = rows(head)
        if not found:
            return ""
        return ('<section class="arow" id="t-row"><p class="k">For your advisor · '
                f'{"a launch row" if len(found) == 1 else f"{len(found)} launch rows"}</p>'
                + "".join(f'<pre class="pre">{esc(x)}</pre>' for x in found)
                + '<p class="d">Your advisor readies it on its launch page. Your press there launches it.</p></section>')

    def noting() -> str:
        c = "blue" if note else "grey"
        return (f'<div class="gap"></div><div class="tab note{"" if note else " g"}{" hint" if waiting else ""}" '
                f'id="r-note" data-k="note" style="--c:var(--{c});--h:var(--{"blue" if waiting else c})" '
                'title="Your side note">✉</div>')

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
    # The answers alone, as the page's own script reads them, and the key
    # Send names, so a page behind the file never sends. The same scripts
    # with no item at all, so a wave arriving reloads nothing.
    data = json.dumps({"wave": wave, "sent": "", "key": key(nn), "note": note,
                       "next": bool(coming),
                       "notes": [{**{k: o[k] for k in ("by", "v", "words")}, "open": o["by"] in waiting}
                                 for o in opinions(side)],
                       "items": [{**{k: it.get(k, "") for k in ("n", "agree", "feedback", "status", "kind")},
                                  "lean": "green" if suggested(it)[0] == "agree" else "red" if it.get("proposed") else "",
                                  "opinions": [{k: o[k] for k in ("by", "v", "words")} for o in opinions(it)]}
                                 for it in items]}).replace("</", "<\\/")
    scripts = (page.TABS + page.ANYWHERE + page.ZOOM + page.COPY + page.SAVE
               + f'<script src="{live.src("charts.js")}"></script>\n<script src="{live.src("clarify.js")}"></script>\n')
    srcs = sources(path)
    cards = lambda: "".join(card(it, srcs[i] if i < len(srcs) else "") for i, it in enumerate(items))
    body = (live.watch(mine) + COPY_LOOK + table_look() + OWN_LOOK
            + (live.part("The items", lambda: f'<div id="items">{replaced()}{cards()}{rowed()}{noted()}</div>\n')
               if items
               else page.blank("No items wait") + "\n")
            + f'<script type="application/json" id="wave">{data}</script>\n' + scripts)
    rail = top + (live.part("The rail", lambda: f'<nav class="nums" id="index">{"".join(map(tab, items))}{noting()}</nav>\n')
                  if items else "")
    return page.render(f"{nn}-clarify", [("", body)], rail, refresh=0)


def files(nn: str) -> list:
    """Every file whose write can move session NN's page: its wave, and who
    drives it, whose mission it is, and what each session is named."""
    out = registry.watched([nn])
    for n in registry.entries():
        own = registry.folder(n)
        out += [os.path.join(own, registry.RECORD), os.path.join(own, plans.PLAN), successor.path(n)]
    return out


# ---- the wave, exported ----------------------------------------------------------

def saved(nn: str, wave: int) -> str:
    """The name Export saves wave `wave` of session NN under: its number,
    its name, then the wave. Session 04, named 04-ports, saves wave 1 as
    04-ports-wave-1.html. A session with no name saves 04-wave-1.html."""
    name = named(nn)
    name = name[len(nn) + 1:] if name.startswith(f"{nn}-") else name
    rest = page.tool("explanation-page").slug(name) if name.strip() else ""
    return "-".join([nn] + ([rest] if rest else []) + ["wave", str(wave)]) + ".html"


def named(nn: str) -> str:
    """Session NN's name while it runs, else its title, or ""."""
    mine = registry.entries().get(nn) or {}
    rec = registry.claude_records().get(mine.get("session_id")) or {}
    return rec.get("name") or mine.get("title", "")


# The case's parts, in the order the page draws them, each with its word.
CASE = (("out", "Leaves out"), ("today", "Today"), ("instead", "Instead"), ("from", "From"),
        ("after", "After"), ("sources", "Sources"))


def blocks(text: str) -> list:
    """A field's lines as Markdown blocks, as the page draws them: each line
    its own paragraph, a list, a table or a fence kept whole, and a
    picture's "Figure: …" right under it, where explanation-page.py reads it."""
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
    """Wave `wave` of session NN as an explanation document's Markdown, as
    explanation-page.py reads one. Its title names the session, the wave and
    its count of items, and its line the session's name. Each item is its
    own section: its question, Phase 1 and decision, its picture, Why,
    Wrong if and its case. Then what comes next. My answers and the
    opinions stay out."""
    name, count = named(nn), f"{len(items)} item{'' if len(items) == 1 else 's'}"
    span = f"items {items[0]['n']} to {items[-1]['n']}" if len(items) > 1 else f"item {items[0]['n']}"
    out = [f"# Session {nn} · Wave {wave} · {count}", "",
           f"Session {nn}{f', named {name},' if name and name != nn else ''} asks wave {wave}: {span}.", ""]
    line = lambda v, sep=" ": sep.join(re.sub(r"^[-•]\s*", "", x.strip()) for x in v.split("\n") if x.strip())
    for it in items:
        rows = [("Question", it.get("question")),
                ("Kind", "Explaining: it shows what exists, and rules nothing." if it.get("kind") else ""),
                ("Phase 1", it.get("phase1"))]
        out += [f"## Item {it['n']}: {it['title']}", ""] + [f"- **{k}** — {line(v)}" for k, v in rows if v] + [""]
        for k in ("decision", "show"):
            out += blocks(it[k]) + [""] if it.get(k) else []
        if it.get("why"):
            reason, *facts = [re.sub(r"^[-•]\s*", "", x.strip()) for x in it["why"].split("\n") if x.strip()]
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
    """Wave N of session NN at /wave-N.html, as an explanation document: a
    file to save, as the Explanation tab's downloads are. A wave gone or
    empty, or one that could not be drawn, answers not found, and so does
    any other address."""
    m = re.fullmatch(r"/wave-(\d+)\.html", rest or "")
    path = dict(waves(nn)).get(int(m.group(1))) if m else None
    if not path:
        return None
    wave = int(m.group(1))
    with open(path) as f:
        head, items = parse(f.read())
    if not items:
        return None
    html = page.tool("explanation-page").exported(explained(nn, wave, head, items), saved(nn, wave)[:-5])
    return (html.encode(), "text/html; charset=utf-8", 200, saved(nn, wave)) if html else None


# The page's contract, lib/live.py's: its address, its draw, its files, its take.
LIVE =live.Page(serve.address("clarify", r"(\d{2})"), drawn, files=files, take=take)


def main() -> None:
    ap = argparse.ArgumentParser()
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
    ap.add_argument("--by", default="")
    ap.add_argument("--why", default="")
    ap.add_argument("--take", default="")
    ap.add_argument("--skip", default="")
    args = ap.parse_args()
    if args.note:
        args.item, args.verdict = NOTE, "feedback"
    if args.verb == "rule" and args.note:
        if not re.fullmatch(r"\d{2}", args.take or args.skip) or (args.take and args.skip):
            fail("rule --note takes --take MM or --skip MM: the session whose side note it rules.")
        args.verdict, args.by = ("take", args.take) if args.take else ("skip", args.skip)

    if not re.fullmatch(r"\d{2}", args.nn):
        fail(f"{args.verb} takes a session number, like 07.")
    if args.verb == "wave":
        write(args.nn, " ".join(args.then.split()))
    elif args.verb == "answers":
        answers(args.nn, args.since)
    elif args.verb == "close":
        close(args.nn, args.chat, args.why, args.answered)
    elif args.verb == "row":
        ride(args.nn)
    elif args.verb == "send":
        send(args.nn)
    elif args.verb == "fix":
        if not args.item:
            fail("fix takes --item N, and the item on stdin.")
        fix(args.nn, args.item)
    elif args.verb == "rule":
        if not (args.item and args.verdict):
            fail("rule takes --item N, and --agree or --feedback.")
        rule(args.nn, args.item, args.verdict, args.by)
    elif not (args.item and args.verdict and re.fullmatch(r"\d{2}", args.by)):
        fail("propose takes --item N and --agree or --feedback, or --note, and --by MM.")
    else:
        propose(args.nn, args.item, args.verdict, args.by, args.why)


if __name__ == "__main__":
    main()
