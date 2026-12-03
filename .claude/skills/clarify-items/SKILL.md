---
name: clarify-items
description: Lays out every item I must rule on, or asked to understand, thought through whole, on my page, its titles in chat.
allowed-tools: Read, Glob, Grep
argument-hint: "[the scope] — omit for the work in hand, or to fold my answers after Send"
---

# Clarify Items

Read `knowledge/0010-playbook/0012-clarifying/the-clarifying-axioms.md` first. Its axioms hold here.

An item is one of two kinds. A ruling item is one thing I rule on. An explaining item shows me one idea, or what exists today, and rules nothing. A wave may mix both. Every item a wave shows is new.

`python3 .claude/tools/clarify-page.py` keeps the wave file. Never Read, Write or Edit one.

## Step 1 — Know which round this is

Your number, as `CLAUDE.md` defines it.

Run `clarify-page.py answers NN`. What it says, and my chat since the wave, set the round.

| It says | My chat since the wave | Do |
|---|---|---|
| `sent` | anything | Go to step 5 |
| `waiting on you` | answers some items, or all | Go to step 5. Only what I answered folds |
| `waiting on you` | asks about an item | Answer it in chat. The wave stays open |
| `waiting on you` | opens a discussion, or a side question | Answer it in chat. The wave stays open, my drafts on it kept |
| `waiting on you` | says to close the wave | Close it with `--chat --why "You closed it in chat."`, marking nothing. Its items come back as a new wave when I return to them |
| `waiting on you` | starts a wholly new subject | Answer it. Ask once, in one line, whether the wave closes. It stays open until I say |
| `waiting on you` | nothing | Say the wave still waits on me, and stop |
| `closed`, folded by you last turn | anything | My Send came late. Say it is already folded, and stop |

Default: a new round starts at step 2.

## Step 2 — Find the items, and order them

Foundations first. An item that exists only if another passes waits for the next round.

One that builds on another sits after it, as its `after`.

A wait names what it waits on, then its need, in one of three forms:

| Form | It says |
|---|---|
| `result:` | What of it the waiter uses |
| `file:` | The path both change |
| `held by your word alone` | My order, naming no need |

No need named → it waits on nothing.

```
after: item 1 · result: its ruling on what a booking does
after: item 1 · file: .claude/tools/drive.py
after: item 1 · held by your word alone
```

`wave` and `fix` refuse any other `after`.

Easy rulings that depend on each other fold into one item.

The rest go weightiest first, up to the cap `.claude/tools/clarify-page.py` `wave` holds. The rest wait, in order.

The happy path comes first.

A round carries what the work needs ruled now. It is never filled.

What comes next is never an item: it takes no agree and no number. It opens the wave, above its first item, as `next:`. Its first line says how many waves come. Its further lines, indented two spaces, are a table: each wave, its items as questions in a few words, and what it waits on. No wave planned → no `next:` line, and my page reads "Nothing comes next." It shows atop my side note, where I write what changes it. In chat, one line under the items says it. "It waits on" names each wave it waits on, as this step's wait rule says: `wave 2 · result: …`.

## Step 3 — Think each one through

Six questions. Each answer is one field.

1. **Frame.** What exactly is ruled? → `question`
   Settled, or not mine, as `.claude/rules/thinking.md` sets → no item.
   Its rule is "Settled is decided by the session".
   Decide it, and say so, with its source.
2. **Today.** What is true now? Read the file. → `today`
3. **Instead.** What else could we do, today included? → `instead`
   First, can a setting, tool or skill do it?
4. **Weigh.** My five axes, in `knowledge/0010-playbook/0013-thinking/the-thinking-axioms.md`. → `why`
   Its first line is the reason. Up to three facts follow.
   It names an axis: want, fast, slow, tokens, friendly, mistakes.
5. **Follow.** Which one fact flips it? Say it in one line. → `wrong`
   A fact a file settles is checked, never the flip.
6. **Commit.** What does agree mean? Its answer is the title.
   The title is nine words at most. → `## ` and the title
   What the title cannot say goes in short lines. → `decision`, optional
   What a reader expects, and agree leaves out. → `out`

## Step 4 — Show only what the item needs

Always `question`, `why`, `wrong` and `sources`.

Every sentence holds nine words at most, the title included.

`wave` counts words as the turn-shape hook counts them. It refuses more.

Each condition met adds its one field. Nothing else shows.

| When it | Add |
|---|---|
| turns on steps in order | a chart in `show`, never a table: `wave` refuses one |
| turns on where files live | a tree in `show` |
| compares things point by point | a table in `show` |
| is none of these | no picture |
| changes what exists | `today` |
| has a real alternative | `instead`, one line each, and why not |
| comes from my feedback | `from`, the words of mine it came from |

A picture is a fence or table in its field. ` ```mermaid ` is a chart. A table draws as rows, its first row the heading. Any other fence is text.

A chart is `flowchart TB`. The page draws it, and I can flip it. It tags each node `:::you`, `:::session`, `:::done` or `:::today`. `{}` is a condition, `[()]` a file. `-->` means then, `-.->` reads. Labels stay short.

A box holding more than its step is a markdown label, one part a line: its step, each person and what they see, then its result. The page bolds the step and each name, and rules the parts apart.

```
S1["`1 · The member books the room
The member: the calendar shows it
Result: the room is held`"]:::done
```

A trouble, something going wrong on the way, is the same box in double bars: `T1[["`…`"]]`. A box holds no other backtick.

Every picture carries its title: `Figure: …`. It is the first line under its fence, indented alike. It says what the picture shows, and how to read. The page centers it under the picture. `wave` refuses a picture with none.

A tree marks changed lines, two spaces past the name. `+` is new, `~` changes, `-` goes: `└── retry.ts   + new`.

The page draws the legend. Never write a style.

The page shows the question, then the title: the answer.

The decision, a team lead's proposal and the picture follow.

Then Why and Wrong if, small and open.

The case folds out, today, instead, from, after and sources.

A part with nothing in it never shows.

In chat, an item shows its number and title alone: the answer. My Transcript tab unfolds the rest from the wave file.

## Step 4b — An explaining item

Which shape explains follows `.claude/skills/2-clarify/SKILL.md` Step 2. Its default is this step's explaining items.

An item showing what exists today, with no choice of mine in it, is an explaining item too.

One idea per item, in the order I need them. Each builds on the one before.

| Its part | What it holds |
|---|---|
| `kind` | `explaining`, always. My page then draws its book, and its button reads Understood |
| The title | the idea's takeaway, as one plain sentence. Never Yes or No |
| `question` | the one thing this item answers, as I would ask it: "What is band 00?" |
| `decision` | the answer, told in short lines: one real case, walked from end to end |
| `show` | its picture, only when Step 4's table asks one |
| `sources` | each file read |

It takes no `why`, `wrong` or `instead`: `wave` refuses them.

It names only what I was given.

My Understood is its agree. It rules nothing: nothing is built, kept as a rule, or written from it. Its fold reads `understood`.

My feedback is my question on that one idea. It comes back as that idea, told again, under a new number.

An idea hiding a choice of mine is two items: the explaining item first, then its ruling item, `after` it.

In chat, its move is an Answer: "Answer: read items 1 to 4, on my page."

## Step 5 — Fold my answers

`clarify-page.py answers NN` prints only my answers, under the wave's state. My chat answers count too.

My side note on the wave prints last, after `Side note:` on Send's line.

It is never a scope.

Fold it as one row of its own, split like feedback.

`Side note: none.` → the fold's last row says "No side note."

On one item, my chat words win over a page draft.

It reads `waiting on you` → mark each one on the page before the round closes: `clarify-page.py rule NN --item N --agree`, or `--feedback` with my words on stdin. An agree in my own words is `--agree`.

It reads `sent` → mark nothing. A sent wave is my record. A mark refused means my Send just closed it: mark no more.

Split each feedback into its parts. Each part gets one outcome.

- `agreed`
- `understood` — my agree on an explaining item. Nothing follows from it.
- `settled` — the rework says exactly my words.
- `new item N` — anything else it opens or changes.
- `answered` — a question, answered in chat before any rework.
- `moved to chat` — a subject that needs a discussion. It comes back as a new item, unless I rule it in chat.

"Explain", on an item, gets its subject explained, never a new proposal.

Show the fold in chat, as one text table: item, by number and title, my words in brief, what it became. A settled part shows its settled line. A new item shows its title beside its number.

An item I left unanswered comes back as it was, under a new number.

Close the round: `clarify-page.py close NN`.

Closed in chat, never Send → add `--chat` and its reason, in one line: `--why "…"`.

I answered it all in chat → add `--chat --answered`. It replaces nothing.

`close` refuses a chat close with neither.

No new item → say it closed, and how many were agreed.

Then build what I agreed, and lay out the next round at once. Come back to me only for a ruling.

## Step 6 — Lay the round out

Check first: each name I was never given is defined in its item. One is not → the round waits until it is.

A wave waits until this session's own helpers end.

Every round goes on my page and in chat: the same items, the same numbers. No number → run `0-session-start` first, then go on.

### On the page

```
python3 .claude/tools/clarify-page.py wave NN <<'EOF'
## Yes. A job stops after three tries.
question: Does a job stop retrying?
decision: The fourth try goes to the dead-letter table.
why: A mistake in one row stops costing tries.
  One bad row has retried forty thousand times since Tuesday.
wrong: Outages outlast three tries.
out: An alert on the dead-letter table.
show: ```mermaid
  flowchart TB
    F[A try fails]:::session --> T{Third try?}
    T -- yes --> D[(dead_letters)]:::done
    T -- no --> F
  ```
  Figure: A job stops on its third failed try.
sources: jobs/retry.ts
EOF
```

Each item opens with `## ` and its title. The tool numbers it.

A field's first line sits after its name. Every further line is indented two spaces, a fence's lines too.

`--then` is what Send types into my pane. My caller names it, for this wave alone.

The tool writes the wave. 1100 draws it in my hub, with a white dot on its number once this session's turn ends, until I send it or it closes in chat.

The wave ends your turn. You wait until I answer it, or tell you something else. `.claude/hooks/wave-written.py` refuses every call after it but `clarify-page.py`'s, and a `transcript.py wait` on what you drive.

An item found wrong before I answer it → `clarify-page.py fix NN --item N`, the fixed item on stdin. It keeps its number. Say it in one line: "Item 13, Cut the project calls, fixed: its title miscounted them."

The wave's whole order found wrong → close it with `--chat --why "…"`, and lay out the fixed one. The new wave replaces it: it opens atop my page on which wave it replaces, and why. My Decisions tab keeps the reason on the closed wave.

A driver's or a session's row rides the wave's own line, addressed to my advisor: `clarify-page.py row NN`, one JSON line on stdin. Never my side note.

`wave` refuses items past its cap. A last item still asking "What do we explore next?" moves to `next:` by itself.

### In chat

One line per item, under the wave's numbers: `**N · its title**`, bold, alone on its line. Nothing else of it is written twice.

Never ask which to start with. I rule in prose, in my own order.

## Never

Never a ruling inside an explaining item. It is its own ruling item.

Never open a gate. The round is the gate.
