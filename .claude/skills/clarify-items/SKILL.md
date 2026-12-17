---
name: clarify-items
description: Lays out every item I must rule on, or asked to understand, thought through whole, on my page, its titles in chat.
allowed-tools: Read, Glob, Grep
argument-hint: "[the scope] — omit for the work in hand, or to fold my answers after Send"
---

# Clarify Items

An item is one of two kinds. A ruling item is one thing I rule on. An explaining item shows me one idea, or what exists today, and rules nothing. A wave may mix both. Every item a wave shows is new.

`python3 .claude/tools/clarify-page.py` keeps the wave file. Never Write or Edit a wave file. This skill reads my answers through `answers`, never the file.

## Step 1 — Know which round this is

Run `clarify-page.py answers NN`. What it says, and my chat since the wave, set the round.

`rounds.md`, beside this file, says what each case does.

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
   A purpose I stated is quoted in each item it serves.
   An example of mine stays an example.
2. **Today.** What is true now? Read the file. → the comparison table's Today column
3. **Instead.** What else could we do, today included? → `instead`
4. **Weigh.** My five axes, in `knowledge/0010-playbook/0013-thinking/the-thinking-axioms.md`. → `why`
   Its first line is the reason. Up to three facts follow.
   It names an axis.
5. **Follow.** Which one fact flips it? Say it in one line. → `wrong`
   A fact a file settles is checked, never the flip.
6. **Commit.** What does agree mean? Its answer is the title.
   → `## ` and the title
   What the title cannot say goes in short lines. → `decision`, optional
   What a reader expects, and agree leaves out. → `out`

## Step 4 — Show only what the item needs

Always `question`, `why`, `wrong`, `sources`, and two pictures in `show`: a chart, its case walked as boxes, then a comparison table, what is proposed beside today. You draw both. `wave` refuses an item missing either.

Mark up to three sources `key:`, the files a verdict must read. Only those gate a verdict.

`wave` counts each sentence's words as the turn-shape hook counts them, the title's too. It refuses past `CLAUDE.md`'s limit.

Each condition met adds its one field. Nothing else shows.

| When it | Add |
|---|---|
| turns on steps in order | its chart walks them, never a table: `wave` refuses one |
| turns on where files live | a tree in `show`, under its chart |
| compares anything else point by point | one more table in `show` |
| changes what a person sees | where I open its picture. None exists → it is made first, in an earlier wave. A flows group lists its looks once, as `protocol-a-group-of-flows.md` rules. I asked to see it → the picture comes next |
| turns on a line's exact words | `today`, quoting it |
| has a real alternative | `instead`, one line each, and why not |
| comes from my feedback | `from`, the words of mine it came from |

How each picture is drawn, its chart, title, tree and legend: `pictures.md`, beside this file.

A box holding more than its step is a markdown label, one part a line: its step, each person and what they see, then its result. The page bolds the step and each name, and rules the parts apart.

```
S1["`1 · The member books the room
The member: the calendar shows it
Result: the room is held`"]:::done
```

A part with nothing in it never shows.

## Step 4b — An explaining item

Which shape explains follows `.claude/skills/2-clarify/SKILL.md`, under "Read what I asked for". Its default is this step's explaining items.

One idea per item, in the order I need them. Each builds on the one before.

| Its part | What it holds |
|---|---|
| `kind` | `explaining`, always. My page then draws its book, and its button reads Understood |
| The title | the idea's takeaway, as one plain sentence. Never Yes or No |
| `question` | the one thing this item answers, as I would ask it |
| `decision` | the answer, told in short lines: one real case, walked from end to end |
| `show` | its chart, always, walking its real case; a table once it sets two things side by side; any other picture Step 4's table asks |
| `sources` | each file read |

It takes no `why`, `wrong` or `instead`: `wave` refuses them.

My Understood is its agree. It rules nothing: nothing is built, kept as a rule, or written from it. Its fold reads `understood`.

My feedback is my question on that one idea. It comes back as that idea, told again, under a new number.

An idea hiding a choice of mine is two items: the explaining item first, then its ruling item, `after` it.

## Step 5 — Fold my answers

`clarify-page.py answers NN` prints only my answers, under the wave's state.

My side note on the wave prints last, after `Side note:` on Send's line.

It is never a scope.

Fold it as one row of its own, split like feedback.

`Side note: none.` → the fold's last row says "No side note."

On one item, my chat words win over a page draft.

It reads `waiting on you` → mark each one on the page before the round closes: `clarify-page.py rule NN --item N --agree`, or `--feedback` with my words on stdin. An agree in my own words is `--agree`.

It reads `sent` → mark nothing. A sent wave is my record. A mark refused means my Send just closed it: mark no more.

Split each feedback into its parts. Each part gets one outcome.

- `agreed`
- `understood` — my agree on an explaining item.
- `settled` — the rework says exactly my words.
- `new item N` — anything else it opens or changes.
- `answered` — a question, answered in chat before any rework.
- `moved to chat` — a subject that needs a discussion. It comes back as a new item, unless I rule it in chat.

"Explain", on an item, gets its subject explained, never a new proposal.

Show the fold in chat, as one text table: item, by number and title, my words in brief, what it became. A settled part shows its settled line. A new item shows its title beside its number.

An item I left unanswered comes back as it was, under a new number.

Close the round by `closing.md`, beside this file.

No new item → say it closed, and how many were agreed.

Then build what I agreed, and lay out the next round at once. Come back to me only for a ruling.

## Step 6 — Lay the round out

Check first: each name I was never given is defined in its item. One is not → the round waits until it is.

A wave waits only on the helpers whose facts its items use.

No number → run `0-session` first, then go on.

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
  | Tries | No limit | Three |
  | A failed job | Runs again | Waits in `dead_letters` |
  Figure: A failing job, before and after.
sources: jobs/retry.ts
EOF
```

Each item opens with `## ` and its title. The tool numbers it.

A field's first line sits after its name. Every further line is indented two spaces, a fence's lines too.

`--then` is what Send types into my pane. My caller names it, for this wave alone.

The wave ends your turn. You wait until I answer it, or tell you something else. `.claude/hooks/wave-written.py` refuses every call after it but `clarify-page.py`'s, and a `transcript.py wait` on what you drive.

An item found wrong before I answer it → `clarify-page.py fix NN --item N`, the fixed item on stdin. It keeps its number. Say it in one line: its number, its title, and what was fixed.

The wave's whole order found wrong → close it with `--chat --why "…"`, and lay out the fixed one. The new wave replaces it: it opens atop my page on which wave it replaces, and why. My Decisions tab keeps the reason on the closed wave.

A driver's or a session's row rides the wave's own line, addressed to my advisor: `clarify-page.py row NN`, one JSON line on stdin. Never my side note.

A last item still asking "What do we explore next?" moves to `next:` by itself.

### In chat

One line per item, under the wave's numbers: `**N · its title**`, bold, alone on its line. Nothing else of it is written twice.

Never ask which to start with. I rule in prose, in my own order.

## Never

Never open a gate. The round is the gate.
