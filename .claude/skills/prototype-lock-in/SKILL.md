---
name: prototype-lock-in
description: Keeps the variation I name as the winner, deletes every other one, then builds the winner at once.
allowed-tools: Read, Edit, Bash, Skill
argument-hint: "g2/v3, or g2/v3 · A: look 1 · B: look 4 — the variation to keep, and one look in each group it holds · omit, and nothing is locked in"
---

# Prototype Lock-in

## Step 1 — Know my subject

Your number, as `CLAUDE.md` defines it. Run `python3 .claude/tools/prototype.py status NN`, and act on what it prints by the table in `.claude/skills/4-prototype/SKILL.md` Step 1.

You drew it yourself from my own words: `code/prototypes/<subject>/ask.json` names your number as its `session` → lock nothing. The recipe's step 6 says who builds it: `knowledge/0010-playbook/0014-prototyping/prototyping-protocols/protocol-the-prototyping-recipe.md`.

## Step 2 — Lock it in

Run `python3 .claude/tools/prototype.py lock-in <subject> g<N>/v<M>`, with the variation I named.

A variation with groups of looks takes one look in each: add `--looks 1,4`, the numbers I named. A group with no look refuses.

Say what it printed.

## Step 3 — Cut the losing looks, then check it whole

The winner is my real site, kept whole → nothing is cut or checked: go to Step 4.

It printed looks that left the record → open the variation's file. Delete each such look's scene, and every picture inside it. Keep every other. The numbers stay as they are.

Looks cut or not, run `python3 .claude/tools/prototype.py check NN <subject> g<N>`, in the background: it takes its turn in my Mac's line, and its end wakes you. Once, it checks every screen, size and language, each press and each person's happy path. It pictures a fault alone: open no other picture. Something wrong → one fix, then one last check, of what failed alone.

## Step 4 — Name the winner

Say its route and its file: `code/prototypes/src/routes/<subject>/g<N>/v<M>.tsx`.

## Step 5 — Build it, at once

You are another company's AI → build nothing. Write your `report.md`, as `AGENTS.md` says, and end there.

The session that made it builds it now, in the same turn: invoke `5-coder` with the winner's file and my words. My lock-in is my yes to the build. My words naming another session hand it to that session instead.

The winner is my real site, kept whole → its lines are written already, in the copy of the session that changed it. Read `python3 .claude/tools/build-copy.py changes NN --diff`, then bring them in: `build-copy.py bring NN`. Nothing is written again. That session stops only after.

Codex drew it → the Claude session behind Codex builds it, by `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-an-outside-ai.md`, under "With Codex".

