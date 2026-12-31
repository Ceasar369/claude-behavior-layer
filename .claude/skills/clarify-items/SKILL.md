---
name: clarify-items
description: Lays out every item I must rule on, or asked to understand, thought through whole, on my page, its titles in chat.
allowed-tools: Read, Glob, Grep
argument-hint: "[the scope] — omit for the work in hand, or to fold my answers after Send"
---

# Clarify Items

An item is one of two kinds. A ruling item is one thing I rule on. An explaining item shows me one idea, or what exists today, and rules nothing. Every item a wave shows is new.

`python3 .claude/tools/clarify-page.py` keeps the wave file. Never Write or Edit a wave file. My answers come through `answers`, never the file.

## Step 1 — Know which round this is

`clarify-page.py answers NN`, and my chat since the wave, set the round. `rounds.md`, beside this file, says what I want in each case.

## Step 2 — The items, and their order

What the work needs ruled now, and nothing to fill the round. Settled, or not mine, by `.claude/moments/thinking.md` under "Settled is decided by the session" → no item.

A wave holds one subject: the whole, or one of its parts. Two parts are two waves, never joined under a wider question. The next waits, as `.claude/moments/thinking.md` rules under "One subject at a time".

The general first: the whole's wave, then each part's, the part before its details. On one level, the most critical: the item whose answer settles, drops or narrows the most others. Two explaining items at most open the rulings, each one I need to rule. `wave` holds the cap. An item that exists only if another passes waits for the next round. Easy rulings that depend on each other fold into one item.

One that builds on another sits after it, as its `after`. A wait names what it waits on, then its need, in one of three forms:

| Form | It says |
|---|---|
| `result:` | What of it the waiter uses |
| `file:` | The path both change |
| `held by your word alone` | My order, naming no need |

```
after: item 1 · result: its ruling on what a booking does
```

No need named → it waits on nothing.

What comes next is never an item. It opens the wave, as `next:`. Its first line says how many waves come. Its further lines are a table: each wave, its question, and what it waits on, in the forms above: `wave 2 · result: …`. Only what my ask still needs is a next wave. None → no `next:` line. In chat, one line under the items says it.

## Step 3 — What every item holds

| Field | What it holds |
|---|---|
| `## ` and the title | What my agree means |
| `question` | Exactly what is ruled |
| `why` | Its first line is the reason, naming one of my axes, in `knowledge/0010-playbook/0013-thinking/the-thinking-axioms.md`. Up to three facts may follow |
| `sources` | Each file it rests on |

Each sentence, the title too, keeps `CLAUDE.md`'s limit. `wave` refuses what breaks these.

## Step 4 — The tool belt

An item holds what I need to answer its question, and nothing else. Each tool comes out when its line is true, alone or with others. None is owed. None pushes another out.

| Tool | Its field | It comes out when |
|---|---|---|
| Comparison table | `show` | Two sides or more differ on what I weigh: before, today, a peer, my co-founder, the proposal |
| Two pictures, a pair | `show` | Both pages exist, and their look matters. One pair for each two compared, even beside a table |
| Prototype | None: `4-prototype` runs first | I have never seen the page. Its item waits until I opened it |
| Chart | `show` | Steps follow in order, and I need their path to answer |
| Table of dates | `show` | The answer changed, and that matters: one was reversed, or never built |
| Tree | `show` | It turns on where files live |
| Explaining item | Its own item, Step 4b | I must understand an idea before I rule |
| Exact words | `today` | It turns on a line's words, quoted |
| My words | `from` | It comes from my feedback, or a purpose I stated |
| What the title cannot say | `decision` | Agree means more. Short lines |
| Wrong if | `wrong` | Something no file settles would flip my answer |
| Instead | `instead` | A real alternative could win. One line, and why not |
| Left out | `out` | I would think agree covers it, and it does not |

Then read the item cold:

1. A tool whose line is false goes. A sentence its pictures already say goes.
2. Sides that differ, or an answer that changed, told in sentences or left out → its table comes out.

A flows group lists its unseen looks once, as `protocol-a-group-of-flows.md` rules.

How each picture is drawn: `pictures.md`, beside this file.

A box holding more than its step is a markdown label, one part a line: its step, each person and what they see, then its result. A part with nothing in it never shows.

```
S1["`1 · The member books the room
The member: the calendar shows it
Result: the room is held`"]:::done
```

## Step 4b — An explaining item

One idea per item, each building on the one before.

| Its part | What it holds |
|---|---|
| `kind` | `explaining` |
| The title | the idea's takeaway, as one plain sentence. Never Yes or No |
| `question` | the one thing this item answers, as I would ask it |
| `decision` | the answer, told in short lines, on one real case |

It takes the belt's pictures, and `sources`, but no `why`, `wrong` or `instead`: `wave` refuses them.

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
why: A mistake in one row stops costing tries.
show: | Point | Today | Proposed |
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

One line per item, under the wave's numbers: `**N · its title**`, bold, alone on its line.

Never ask which to start with. I rule in prose, in my own order.

## Never

Never open a gate. The round is the gate.
