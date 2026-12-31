---
name: session-resume
description: Resumes any session I point at, prepared or not, from its conversation, kept 30 days, in a fresh successor that takes its seat; bare, it is that successor's first steps. "Resume session 23" and "Resume the handover" mean this skill.
allowed-tools: Read, Glob, Grep, Bash, Skill
argument-hint: "[NN [account A] [model M] [effort E]] — NN resumes that seat; bare, this session is the successor taking it"
---

# Session Resume

`/session-resume NN` is done before you read this: `.claude/hooks/session-resume.py` saves seat NN's conversation when it runs or was never saved, then launches its successor. Reaching this line with a number means the hook did not fire. Report that, and stop.

Bare, you are the successor. Go on below.

## Step 1 — Take the seat

Your first message names what you read, whole: the report your predecessor wrote, then its last conversation. One not read yet → read it now. Open an earlier conversation only for a fact these lack.

## Step 2 — Take the role

A role skill's description starts "Makes this session" or "Puts this session". `coder-checklist` and `session-checklist` are two more.

`grep -h '^→ ran ' .claude/state/sessions/NN/handovers/*.md` lists each skill run, as `→ ran <skill> <words>`. Find the last one naming a role skill that still exists in `.claude/skills/`.

Run that skill, with the same words. None found → go on.

Its steps that take a seat or a number are skipped: the seat is held. Its line against reading a handover never binds a successor.

`coder-checklist` or `session-checklist` → go on at once, by `coder-checklist`'s step 6, then your own skill's step 3, from the list as it stands: `objectives.md` in your folder, or your mission's objectives file. Never write the list again. Steps 3 to 6 below are skipped, and nobody types you a word first.

## Step 3 — Know where the work stands

No report → read each one that exists.

- My mission. `grep -l '"title": "<my name>"' .claude/state/sessions/*/stages.json` finds my plan. Its mission with my name as `title` names my mission's `file`. Read it whole.
- My plan, `.claude/state/sessions/NN/stages.json`, with every mission file whose session has not stopped, and every file in `.claude/state/sessions/NN/answers/`. Then run `python3 .claude/tools/needs.py show NN`, and for each session still running, `python3 .claude/tools/clarify-page.py answers SS`.
- My newest wave, the highest K in `.claude/state/sessions/NN/waves/wave-K.md`, whole.
- My prototype: `python3 .claude/tools/prototype.py status NN`.

## Step 4 — Say where the work stands

One line: my work, and where it stands. A plan's line says which missions run, which stopped, and which are ready.

## Step 5 — Lay out the next steps

Invoke `clarify-steps`, with my work as its scope.

## Step 6 — Work on them

Carry out each step this seat owns, a team lead's by `1-team`'s steps. `.claude/moments/thinking.md` says what stops you, under "Finish what was asked".
