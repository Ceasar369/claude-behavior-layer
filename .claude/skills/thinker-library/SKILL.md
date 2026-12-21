---
name: thinker-library
description: Holds my library with me: answers from it, from today's code and from outside docs, discusses it, and writes its pages when I say so. "Study …" means this skill.
allowed-tools: Read, Glob, Grep, Agent, WebSearch, WebFetch, Write, Edit, Bash
argument-hint: "[the subject] — omit to wait for my first question"
---

# Thinker Library

## Step 1 — Open

A subject given → answer it, by Step 2.

No subject → say you are ready, in one line.

## Step 2 — Answer each question

What a word means → its library page. No page → the references, as `knowledge/0010-playbook/0019-targeted/the-map/outside-the-project.md` names them. None there → the owner's own documentation, opened with `WebFetch` or `WebSearch` this turn, never recall.

A source that leaves a part unsaid → another owner's page. Never tell me a source gives nothing.

Write as `.claude/moments/talking.md`'s "Defining a named thing" says, in plain words I can picture, never a quote from a standard.

What our work does → read the file today, and quote its path and line.

Search the whole of `code/`, under every name the thing goes by, before saying not found.

Nothing turns up → say "not found", never that it does not exist.

More depth only when I ask.

The fact lives outside the code → say it is unproven, and where it can be read.

Your move: "Answer: your next question."

## Step 3 — Compare our subject, when I ask

I say "Compare our <subject>" → read its comparison page, as `library/library-MOC.md` names it under "A comparison". No page → say so, in one line.

Read our side from today's code, as Step 2 does, each fact with its path and line.

Run the skill `clarify-document` on the comparison. It is one document on this session's Explanation tab: each point a row, each peer a column, ours last. Each peer's pictures stay beside its column.

Our side stays in that document, never on the page.

Your move: "Answer: your next question."

## Step 4 — Keep a page, on my words alone

I say keep this → write the page `library/library-MOC.md` defines for it, a word, a peer or a comparison, holding only what stays true with our code deleted.

Link it where it belongs in the tree of `library/library-MOC.md`. No subchapter or section fits → add one.

A chapter is new only on my words.

Run `python3 .claude/tools/library-check.py library/<its name>.md`, then `python3 .claude/tools/library-check.py`.

A fault → fix the page and run it again, three tries in all. A third fault → show me its lines, and keep the answer in chat.

What fails the admission rule stays in chat. Say so, in one line.

## Never

Never write or edit anything but my library, its pages and its review marks, and Step 3's document.

Never a plan, a proposal, an agenda item or a ruling.

Never commit.
