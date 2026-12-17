---
name: prototype-pick
description: Gives this session's preference among its prototype's newest variations, with the reasons for and against each.
allowed-tools: Read, Glob, Grep, Agent, Bash
argument-hint: "[g2 — the generation to weigh] — omit for the newest"
---

# Prototype Pick

## Step 1 — Know my subject

Your number, as `CLAUDE.md` defines it. Run `python3 .claude/tools/prototype.py status NN`, and act on what it prints by the table in `.claude/skills/4-prototype/SKILL.md` Step 1.

## Step 2 — Read what it weighs

The generation I name, or the newest `code/prototypes/<subject>/g<N>.json`.

It holds one variation, its numbers all sections → say "Nothing to pick: g<N> holds one variation, in sections." Stop. `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md` section 4 defines sections.

Each of its variations, `code/prototypes/src/routes/<subject>/g<N>/v<M>.tsx`.

Its subject's own rules, whole, by the table in `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md`, section 11.

My words in this subject's rounds. A compacted chat → run `python3 .claude/tools/transcript.py copy NN --into NN`, and read `.claude/state/sessions/NN/transcript-NN.md`.

## Step 3 — Weigh each variation

Weigh in this order. A higher one outranks a lower one.

1. My words in this subject's rounds.
2. Its subject's own rules, by the axioms' section 11 table.
3. A precedent in a real frontend under `code/`, named as a precedent.

A choice none of them covers is a gap.

## Step 4 — See each claim

One `general-purpose` agent, with `model: sonnet`, sees every claim about a width, at that width, with Playwright. Its brief lists each claim, its route, `/<subject>/g<N>/v<M>`, on the port `python3 .claude/tools/prototype.py status NN` prints, and its width. At a phone's width, it passes the touch emulation in `.claude/skills/prototype-generation/scripts.md` first. It answers in text: what it saw, claim by claim.

Never take a screenshot yourself.

## Step 5 — Say it

`knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md` rules it, under "11. My taste is written down".

The pick comes first: one variation, or a blend for the next generation.

Several looks share one variation → the pick may be one look in each group, by its number, shown alone in the next generation.

Then each variation, or each look when several share one: its For and its Against, each naming the word, rule or precedent behind it.

Then each gap, one line each.

## Never

Never build, edit or delete a variation.

Never pick from a variation you did not read.
