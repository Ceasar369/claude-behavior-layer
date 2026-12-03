---
name: session-successor
description: Takes the seat of a session handed over to this one, reloads its role, reads where its work stands, a team lead's plan included, lays out the next steps, then works on them.
allowed-tools: Read, Glob, Grep, Skill
argument-hint: "takes no words; run it once this session holds the handed-over number"
---

# Session Successor

## Step 1 — Take the seat

Your number, NN, as `CLAUDE.md` defines it. Your folder is `.claude/state/sessions/NN/`.

Every file in `.claude/state/sessions/NN/handovers/` is read, whole, oldest first. One not read yet → read it now.

## Step 2 — Take the role

A role skill's description starts "Makes this session" or "Puts this session".

The handovers log each skill run as `→ ran <skill> <words>`. Find the last one naming a role skill that still exists in `.claude/skills/`.

Run that skill, with the same words. None found → go on.

Its steps that take a seat or a number are skipped: the seat is held. Its line against reading a handover never binds a successor.

## Step 3 — Read where the work stands

Read each one that exists.

- My mission. `grep -l '"title": "<my name>"' .claude/state/sessions/*/stages.json` finds my plan. Its mission with my name as `title` names my mission's `file`. Read it whole.
- My plan, `.claude/state/sessions/NN/stages.json`, with every mission file whose session has not stopped, and every file in `.claude/state/sessions/NN/answers/`. Then run `python3 .claude/tools/needs.py show NN`, and for each session still running, `python3 .claude/tools/clarify-page.py answers SS`.
- My newest wave, the highest K in `.claude/state/sessions/NN/waves/wave-K.md`, whole.
- My prototype: `python3 .claude/tools/prototype.py status NN`.

## Step 4 — Say where the work stands

One line: my work, and where it stands. A plan's line says which missions run, which stopped, and which are ready.

## Step 5 — Lay out the next steps

Invoke `clarify-steps`, with my work as its scope.

## Step 6 — Work on them

Carry out each step this seat owns, a team lead's by `1-team`'s steps. `.claude/rules/thinking.md` says what stops you, under "Finish what was asked".
