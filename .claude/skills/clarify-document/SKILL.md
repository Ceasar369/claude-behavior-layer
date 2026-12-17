---
name: clarify-document
description: Writes one document that shows me a subject whole, in this session's Explanation tab on 1100.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent
argument-hint: "[the subject, or my feedback on this session's document] — omit for this session's own work, whole"
---

# Clarify Document

When an explanation takes a document follows `.claude/skills/2-clarify/SKILL.md`, under "Read what I asked for".

One document per run. Its file is one entry in this session's Explanation tab.

One document per subject. A subject already in `explanations/` is rewritten there, never a second file.

It explains with charts and tables. Prose only reads them.

## Step 1 — Know my number

No `record.json` in `.claude/state/sessions/NN/` → run the skill `0-session` first, then go on.

## Step 2 — Take the subject

An argument naming a subject → that subject.

No argument → this session's own work, whole: what it is, what was ruled, what is built, what is open.

My words are feedback on a document in `.claude/state/sessions/NN/explanations/` → edit that file, then Step 9.

My words name one part to write → write that part alone, then stop for my review. Each later part is written the same way, into the same file.

## Step 3 — Read before writing

Run `python3 .claude/tools/transcript.py copy NN --into NN`. Read `.claude/state/sessions/NN/transcript-NN.md` whole.

Read every file the subject touches: missions, waves, briefs, reports, code.

A read across many files goes to `Explore` helpers, as `.claude/rules/thinking.md` rules. Each returns its facts with the file and line each rests on.

## Step 4 — Say back what it makes clear, only when I ask

The list says who reads it: me, or someone I send it to. Then one line per thing it makes clear, in my words, wherever I said them. Each line names what the document answers, never the answer. A short list: no section titles, no charts.

My words say I am unsure what it should cover, or ask for its list → the rest of this step. Otherwise → Step 5 with the list as it stands: nothing in chat, no ruling asked.

Write its list as the document's first version: `.claude/state/sessions/NN/explanations/<name>.md`, its name two or three words in kebab case, `settings-page.md`. It holds its `# ` title, the line `For you. Waiting on your yes before it is written.`, then `## What it makes clear` and the list.

Show the same list in chat. Its move is one Ruling: write the document from this list. The turn ends there.

My correction → redraw the file and the list in chat. My yes → Step 5.

## Step 5 — Find the story

Answer three questions: who reads it, what kind of subject, each part's state.

Who reads it: me, or someone I send it to. Someone I send it to: it ends with our questions to them.

Its kind sets the answer's picture, and how the document ends.

| Kind | Like | The answer's picture | It ends with |
|---|---|---|---|
| Our own subject | the settings page; 1100's tabs | every part, and its state | what waits on me |
| A document someone sent | a partner's deck; a teammate's draft | its flow, laid against ours | questions for its author |
| An outside subject | a standard; a rule per region | how it works, and where it meets us | what it asks of us |
| A problem | records deleted by mistake | the cause, step by step | the fix, and its proof |
| A comparison | two email vendors | the options, on the same points | what would flip the pick |

Each part's state sets how its section shows.

| State | It means | Its section shows |
|---|---|---|
| Built | it exists in code, and runs | its mechanism, one real run walked |
| Ruled | I ruled it; nothing runs yet | the same picture; it never says it runs |
| Assumed | a session's stand-in | who assumed it, and what would prove it |
| Open | it waits on my ruling, or my hands | its question, under what waits on me |
| Outside | another party sets it | its source, and the date it was read |
| Parked | I set it aside on purpose | one line where it belongs, never a section |

Say the subject's answer in three sentences, to yourself. It becomes the title and the opening.

The list, agreed or unasked, sets the parts I need to hold the subject whole. Each part with a picture is one section, its heading the part's takeaway, as a sentence. A part with no picture folds into the summary.

Order the sections so each zooms into the one before.

Several people pass the same steps under different rules → one subsection per person, not per step. The overview shows them as lanes, side by side.

## Step 6 — Write it

Write the document over its first version.

Its format is the docstring of `.claude/tools/explanation-page.py`. Follow it exactly.

The parts, in order:

1. `# ` the title: the subject's takeaway, one sentence.
2. One line: who it is for, and what it comes from.
3. `## Summary`: three sentences, then the one chart that frames the subject.
4. The sections from Step 5.
5. One section for the ending the subject's kind sets. Two things or fewer waiting on me: each is an Open note saying who holds it. More than two: one table, what waits and who holds it, with no Open note repeating a row.
6. `## Sources`: every file read, each its repo-relative path as code.

A quote only where my exact words matter: a Ruled note.

No citation inside a sentence. Sources sit at the end. A Ruled note ends with where I said it. A document built from a source file opens each section with the part it matches.

An example names its own case: its party, and its place. A test-data name says it is test data.

## Step 7 — The words

Every rule of `.claude/rules/talking.md` under "Clarity" holds.

Plain words. A definition is written as `[^term]`.

An example sits inside `{{…}}` in its line, or in an Example note. Both wear the Example colour.

A choice not yet made takes a general name. One Open line names its candidates.

A Ruled note quotes my words, then where I said them.

What a session assumed is an Assumed note. A walked case is an Example note.

A note serving a paragraph follows it. Notes that stand alone sit together.

No history of how the work came to be. A problem's own steps are its subject.

## Step 8 — The charts

One claim per picture, a chart or a table. Its title states it: `Figure: …`, the line under a chart's fence or a table's last row. The page centers it under the picture.

Pick by question. What happens next, or which path? `flowchart`. Who asks whom, in what order? `sequenceDiagram`. What states can it be in? `stateDiagram-v2`. How do options compare? A table, one row per option. What is one thing? A key-facts list, `**Key** — value`. Where do files live? A `text` fence tree, its changes marked `+`, `~`, `-`.

A chart leads every section, always, even when my brief asks a table. A table never replaces it. A section setting things side by side, like today, our peers and our proposal, always holds a comparison table under its chart, never sentences. Its columns: `.claude/skills/clarify-items/pictures.md`. Any other sentence or table adds only what the chart cannot hold.

Three sentences and two notes per section, at most. One short line under a picture, its title and Open lines aside. Under 800 words, charts and sources aside. My word may lift 800, never a section's size. Five definitions at most, each a name I was never given.

The summary's picture maps the subject; each later section zooms into one part.

`.claude/skills/clarify-document/every-picture.md` shows every picture once, on one real subject.

A box's colour is its kind of question or outcome: `size{"Over 20 rows?"}:::blue`. The colours are `KINDS` in `.claude/tools/explanation-page.py`.

A section's overview names each colour once, as a line `%% blue: Size check`. The page draws its legend.

A colour keeps its meaning across the whole document.

Write a chart in the direction it opens: `flowchart TD` or `flowchart LR`. The page keeps it.

A chart past eight boxes is an overview, a section's first subsection. One subsection per main branch follows it. Each branch's chart is cut from the overview, with the same boxes and words.

A straight chain past five boxes keeps every step. Above it, an overview chain shows the case in blocks, each block one stage. Right below, each block gets its own chain, its steps a box each.

A question box holds one question. A step box is the clarify page's box: a markdown label, one part a line. Its step first, then each actor and what they see or do, then its result. An actor is the end user, an admin, or a vendor by its role. Never a title plus its restatement, never a rule's name.

```
mail["`3 · The member proves an email address
The member: opens the link in the email
The email vendor: returns the delivery
Result: the address is proven`"]:::violet
```

A fallback is its own branch: a question, `"Passes?"`, then `-- "no" -->` to the fallback. Several options are one box each. Options that run at the same time say so on their arrows.

A doubt never sits in a box. It is an Open line under the chart. So is a step that can fail when the source names no fallback. A fallback the source never names is never drawn.

No arrow crosses another, or runs through a box. The check names each one.

Fix a crossing by moving boxes and reordering lines, never by copying a box.

A chart still crossing → add the line `%% elk` under its first line.

Three tries in all, then report each crossing left.

Every label is quoted: `photo["Add your photo"]`. Every branch's arrow carries its condition: `-- "no" -->`.

An id is one short lowercase word. Never `end`. Never one starting with `o` or `x`.

Spaces round every arrow.

A sequence diagram names each party `participant A as App's server`. A message holds no semicolon.

## Step 9 — Check it

Run `python3 .claude/tools/explanation-page.py check <file>`.

Fix every line it prints. Run it again, until it prints only its count.

Three runs still failing → stop, and say each line it printed.

## Step 10 — Read it cold

Launch one `general-purpose` agent in the background, with `model: haiku`, while Step 9 runs. Its brief alone: read the file whole, then list every word a non-technical reader would stop at, and every claim with no source.

Fix each one it lists that holds. Run Step 9 again.

## Step 11 — Report

In chat, its title and one line: what it shows, in this session's Explanation tab on 1100. Nothing it holds is repeated in chat.

## Never

Never write a document outside `.claude/state/sessions/NN/explanations/`.

Never a decision in the document. Open rulings it meets follow `.claude/skills/2-clarify/SKILL.md`, under "Open rulings a shape meets".
