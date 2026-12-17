---
name: prototype-lock-in
description: Keeps the variation I name as the winner, deletes every other one, then builds the winner at once.
allowed-tools: Read, Edit, Bash, Skill
argument-hint: "g2/v3, or g2/v3 · A: look 1 · B: look 4 — the variation to keep, and one look in each group it holds · omit, and nothing is locked in"
---

# Prototype Lock-in

## Step 1 — Know my subject

Your number, as `CLAUDE.md` defines it. Run `python3 .claude/tools/prototype.py status NN`, and act on what it prints by the table in `.claude/skills/4-prototype/SKILL.md` Step 1.

## Step 2 — Lock it in

Run `python3 .claude/tools/prototype.py lock-in <subject> g<N>/v<M>`, with the variation I named.

A variation with groups of looks takes one look in each: add `--looks 1,4`, the numbers I named. A group with no look refuses.

Say what it printed.

## Step 3 — Cut the losing looks

It printed looks that left the record → open the variation's file. Delete each such look's scene, and every picture inside it. Keep every other. The numbers stay as they are.

Then run `python3 .claude/tools/prototype.py check NN <subject> g<N>`, and open its pictures. Something wrong → one fix, then one last check.

## Step 4 — Name the winner

Say its route and its file: `code/prototypes/src/routes/<subject>/g<N>/v<M>.tsx`.

## Step 5 — Build it, at once

You are another company's AI → build nothing. Write your `report.md`, as `AGENTS.md` says, and end there.

The session that made it builds it now, in the same turn: invoke `5-coder` with the winner's file and my words. My lock-in is my yes to the build. My words naming another session hand it to that session instead.

Codex drew it → the Claude session behind Codex builds it, by `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-an-outside-ai.md`, under "With Codex".

## Never

The steps above hold each never.
