---
name: clarify-wave-document
description: Writes one document explaining a session's open wave, every item with this session's verdict. "Explain session NN's wave" means this skill.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent
argument-hint: "NN — the session whose open wave it explains; my words name it"
---

# Clarify Wave Document

One document explains one session's open wave, item by item, with your verdict on each.

Its verdicts live in that document alone. I place them on the wave myself.

## Step 1 — Take the wave

1. NN is the session my words name. MM is your own number, as `.claude/skills/clarify-document/SKILL.md` Step 1 sets it.
2. Its open wave is the one `python3 .claude/tools/clarify-page.py answers NN` reads as waiting on you: `.claude/state/sessions/NN/waves/wave-N.md`.
3. No wave waiting → say so in one line, and stop.

## Step 2 — Weigh each item

1. Weigh every item, and its side note, as `.claude/skills/team-answer/SKILL.md` Step 4 weighs it: its reads, its checks, its verdict's shape.
2. An agree keeps what was checked. A feedback keeps its Wrong, Fix and Source, and Peers when that step asks it.

## Step 3 — Write the document

Write it by `.claude/skills/clarify-document/SKILL.md`, Steps 5 to 9. Its subject is wave N of session NN. The parts below replace its Steps 2 to 4.

Its file is `.claude/state/sessions/MM/explanations/session-NN-wave-N.md`. A second run rewrites it.

The parts, in order:

1. `# ` the title: the wave's takeaway, and your count of agree and feedback.
2. One line: `For you. Session NN's wave N, my verdict on each item.`
3. `## Summary`: three sentences, what the wave decides and what your feedback changes. Its chart: one box per item, in order, each coloured by your verdict. Under it, one table: each item's number, title, verdict, and reason in a few words.
4. One `## ` section per item, in the wave's order, its heading the item's title.
5. The ending, `## What waits on you`: one Open note saying you place each verdict on session NN's page yourself, and nothing is placed there. Your side note follows it, as a key-facts list, or the line `No side note.`
6. `## Sources`: the wave's file, then every file you read to weigh it.

Each item's section holds, in order:

1. Its chart: the item's own `show:` chart, as written. None → one chart of its decision, by Step 7 of `clarify-document`.
2. Each table the item holds, whole, with its `Figure:` line. Two pictures take one line: what they show.
3. What session NN proposes: its decision, in three plain sentences at most. An explaining item says what it shows instead.
4. Your verdict, last, as a key-facts list:

| Verdict | Its rows, in order |
|---|---|
| Agree | `**My verdict** — Agree`, `**Why** — what was checked` |
| Feedback | `**My verdict** — Feedback`, `**Wrong**`, `**Fix**`, `**Source**`, then `**Peers**` when it holds |

A chart or table copied from the wave keeps its words. Its box colours and ids change only where Step 8's check of `clarify-document` asks.

Every item is covered whole. The 800 words `clarify-document` allows hold per item, copied charts and tables aside.

## Step 4 — Report

`clarify-document` Step 9 is the turn's body. No verdict shows in chat.

Your move: `Action: place each verdict on session NN's page, from my document.`

## Never

Never run `clarify-page.py propose`, nor write `answers/`.

Never place, send or type a verdict outside the document. Never edit the wave.
