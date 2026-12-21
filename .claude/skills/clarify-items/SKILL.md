---
name: clarify-items
description: Lays out every item I must rule on, or asked to understand, thought through whole, on my page, its titles in chat.
allowed-tools: Read, Glob, Grep
argument-hint: "[the scope] — omit for the work in hand, or to fold my answers after Send"
---

# Clarify Items

An item is one of two kinds. A ruling item is one thing I rule on. An explaining item shows me one idea, or what exists today, and rules nothing. A wave may mix both. Every item a wave shows is new.

`python3 .claude/tools/clarify-page.py` keeps the wave file. Never Write or Edit a wave file. My answers come through `answers`, never the file.

## Step 1 — Know which round this is

`clarify-page.py answers NN`, and my chat since the wave, set the round. `rounds.md`, beside this file, says what I want in each case.

## Step 2 — The items, and their order

What the work needs ruled now, and nothing to fill the round. Settled, or not mine, by `.claude/moments/thinking.md` under "Settled is decided by the session" → no item.

The most critical first: the item whose answer settles, drops or narrows the most others. Then foundations, the happy path, and the weightiest, up to the cap `wave` holds. An item that exists only if another passes waits for the next round. Easy rulings that depend on each other fold into one item.

One that builds on another sits after it, as its `after`. A wait names what it waits on, then its need, in one of three forms:

| Form | It says |
|---|---|
| `result:` | What of it the waiter uses |
| `file:` | The path both change |
| `held by your word alone` | My order, naming no need |

```
after: item 1 · result: its ruling on what a booking does
after: item 1 · file: .claude/tools/drive.py
after: item 1 · held by your word alone
```

No need named → it waits on nothing.

What comes next is never an item. It opens the wave, above its first item, as `next:`. Its first line says how many waves come. Its further lines, indented two spaces, are a table: each wave, its items as questions in a few words, and what it waits on, in the forms above: `wave 2 · result: …`. Only what my ask still needs is a next wave: no measuring later, no idea of yours. None → no `next:` line. In chat, one line under the items says it.

## Step 3 — What each field holds

| Field | What it holds |
|---|---|
| `## ` and the title | What my agree means |
| `question` | Exactly what is ruled |
| `decision` | What the title cannot say, in short lines. Optional |
| `why` | Its first line is the reason, naming one of my axes, in `knowledge/0010-playbook/0013-thinking/the-thinking-axioms.md`. Up to three facts follow |
| `wrong` | The one fact that flips it, in one line. Never a fact a file settles |
| `instead` | Each real alternative, one line, and why not |
| `out` | What a reader expects, and agree leaves out |
| `sources` | Each file it rests on |
| `show` | Its pictures |

A purpose I stated is quoted in each item it serves.

## Step 4 — Show only what the item needs

A ruling item always takes `question`, `why`, `wrong`, `sources`, and two pictures in `show`: a chart, its case walked as boxes, then a comparison table, what is proposed beside today. Each sentence, the title too, keeps `CLAUDE.md`'s limit. `wave` refuses what breaks these.

Each condition met adds its one field. Nothing else shows.

| When it | Add |
|---|---|
| turns on steps in order | its chart walks them, never a table |
| turns on where files live | a tree in `show`, under its chart |
| compares anything else point by point | one more table in `show` |
| changes what a person sees | where I open its picture. None exists → it is made first, in an earlier wave. A flows group lists its looks once, as `protocol-a-group-of-flows.md` rules. I asked to see it → the picture comes next |
| turns on a line's exact words | `today`, quoting it |
| has a real alternative | `instead` |
| comes from my feedback | `from`, the words of mine it came from |

How each picture is drawn: `pictures.md`, beside this file.

A box holding more than its step is a markdown label, one part a line: its step, each person and what they see, then its result. A part with nothing in it never shows.

```
S1["`1 · The member books the room
The member: the calendar shows it
Result: the room is held`"]:::done
```

## Step 4b — An explaining item

One idea per item, in the order I need them. Each builds on the one before.

| Its part | What it holds |
|---|---|
| `kind` | `explaining`, always |
| The title | the idea's takeaway, as one plain sentence. Never Yes or No |
| `question` | the one thing this item answers, as I would ask it |
| `decision` | the answer, told in short lines: one real case, walked from end to end |
| `show` | its chart, always, walking its real case; a table once it sets two things side by side; any other picture Step 4's table asks |
| `sources` | each file read |

It takes no `why`, `wrong` or `instead`: `wave` refuses them.

My Understood is its agree. It rules nothing: nothing is built, kept as a rule, or written from it.

My feedback is my question on that one idea. It comes back as that idea, told again, under a new number.

An idea hiding a choice of mine is two items: the explaining item first, then its ruling item, `after` it.

## Step 5 — Fold my answers

On one item, my chat words win over a page draft.

`waiting on you` → mark each one I answered on the page before the round closes: `clarify-page.py rule NN --item N --agree`, or `--feedback` with my words on stdin. An agree in my own words is `--agree`.

`sent` → mark nothing. A sent wave is my record.

Each feedback splits into its parts. Each part gets one outcome:

- `agreed`
- `understood` — my agree on an explaining item.
- `settled` — the rework says exactly my words.
- `new item N` — anything else it opens or changes.
- `answered` — a question, answered in chat before any rework.
- `moved to chat` — a subject that needs a discussion. It comes back as a new item, unless I rule it in chat.

"Explain", on an item, gets its subject explained, never a new proposal.

The fold shows in chat, as one text table: item, by number and title, my words in brief, what it became. A settled part shows its settled line. A new item shows its title beside its number. My side note is its last row, split like feedback, never a scope. None → "No side note."

An item I left unanswered comes back as it was, under a new number.

`closing.md`, beside this file, holds the commands that close the round.

No new item → say it closed, and how many were agreed.

Then build what I agreed, and lay out the next round at once. Come back to me only for a ruling.

## Step 6 — Lay the round out

Each name I was never given is defined in its item.

No number → run `0-session` first.

### On the page

```
python3 .claude/tools/clarify-page.py wave NN <<'EOF'
## Yes. A job stops after three tries.
question: Does a job stop retrying?
decision: The fourth try goes to the dead-letter table.
why: A mistake in one row stops costing tries.
wrong: Outages outlast three tries.
out: An alert on the dead-letter table.
show: ```mermaid
  flowchart TB
    F[A try fails]:::session --> T{Third try?}
    T -- yes --> D[(dead_letters)]:::done
    T -- no --> F
  ```
  Figure: A job stops on its third failed try.
  | Point | Today | Proposed |
  |---|---|---|
  | Tries | No limit | Three {New} |
  | A failed job | Runs again | Waits in `dead_letters` {New} |
  Figure: A failing job, before and after.
sources: jobs/retry.ts
EOF
```

The tool numbers each item. A field's first line sits after its name. Every further line is indented two spaces, a fence's lines too.

`--then` is what Send types into my pane. My caller names it, for this wave alone.

The wave ends your turn. Nothing resting on an unanswered item moves, and no second wave opens, until I answer. A session you drive that wakes you is still handled, by `team-drive`.

An item found wrong before I answer it → `clarify-page.py fix NN --item N`, the fixed item on stdin. It keeps its number. Say it in one line: its number, its title, and what was fixed.

The wave's whole order found wrong → close it with `--chat --why "…"`, and lay out the fixed one.

A driver's or a session's row rides the wave's own line, addressed to my advisor: `clarify-page.py row NN`, one JSON line on stdin. Never my side note.

### In chat

One line per item, under the wave's numbers: `**N · its title**`, bold, alone on its line. Nothing else of it is written twice.

Never ask which to start with. I rule in prose, in my own order.

## Never

Never open a gate. The round is the gate.
