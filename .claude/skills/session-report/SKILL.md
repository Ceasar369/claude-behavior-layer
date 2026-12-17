---
name: session-report
description: Writes where this session's work stands into its folder, and says it in chat. "Write your report" means this skill.
allowed-tools: Read, Glob, Grep, Write
argument-hint: "[handover] — the report my successor reads first; omit for the one you or my lead reads"
---

# Session Report

## Step 1 — Know my number

No `record.json` in `.claude/state/sessions/NN/` → run the skill `0-session` first, then go on.

## Step 2 — Take the time

Run `date "+%Y-%m-%dT%H:%M:%S"`. Its line is the report's bookmark.

## Step 3 — Take the work from what I hold

This conversation holds the work. Write from it alone. Never copy or read my own transcript, nor a file I already read.

`handover` → write Step 4's report at once, to `.claude/state/sessions/NN/handovers/report.md`. Skip Step 3b. Say one line in chat: "My handover report is written." Then stop, or go on with `session-handover` when it called this skill.

Otherwise find my mission: `grep -l '"title": "<my name>"' .claude/state/sessions/*/stages.json`. A match is my plan, in my team lead's folder. Its mission with my name as `title` names my mission's `file`.

## Step 3b — Check my objectives

A mission found → its objectives file sits beside it, `missions/<id>-objectives.md` in the same folder. Read it whole.

My lead stopped this mission before its end → write the report all the same. List each unmarked line under "## Stopped before", word for word. Mark none of them.

Otherwise, any line still `- [ ]`, or with no `Shown:` line under it → write no report. Say in chat which lines are unmarked, then mark them as `knowledge/0010-playbook/0011-teams/the-mission-rules.md` rules, under Objectives.

No mission, or no objectives file → go on.

## Step 4 — Write the report

Write `.claude/state/sessions/NN/report.md` with the Write tool. It replaces any report before it.

```
# <the work, in a few words> · read to <the bookmark>

Stale once `python3 .claude/tools/transcript.py new NN --since <the bookmark>` prints a `User` turn.
```

Then these sections, in order, each a `##`:

- **Agreed** — what I ruled, or agreed to. Each quotes my words. A successor's report carries on what the one it read held, still true.
- **Done** — what changed on disk, one line each, then each check with its proof.
- **Next** — what is left, and who does it. In a handover, the exact next step comes first, then each file it needs, by its path: my mission and its objectives, my plan, my open wave, my prototype, and what runs, with its command.
- **Open** — each question I still rule on.

A mission's Report section names more → each part goes under Done.

An empty section → one line saying so.

`.claude/rules/talking.md` rules its voice, under "Writing for another reader". This session's own work names its number, never "I".

## Step 5 — Say it

Say the report's Agreed, Next and Open in chat, in `clarify-where-we-stand`'s shape. Name the report under Done. Then wait.

A mission → the turn's Done line reads "`.claude/state/sessions/NN/report.md`: my final report. <id> is complete."

MM is my plan's folder. My lead drives my mission when `.claude/state/sessions/MM/drive.json` reads `"state"` running or paused, and its `"drive"` holds `plan`, my stage or my id.

Driven → its move reads "Wait: session MM, my team's lead, checks <id>. Its report: `.claude/state/sessions/NN/report.md`."

Not driven → its move reads "Action: tell session MM <id> is complete. Its report: `.claude/state/sessions/NN/report.md`."

Next holds steps for my hands → lay them out whole first, above the move. Each names its clicks, its copy block inside it. Driven, the move stays the Wait. Not driven, it reads "Action: do steps 1 to N above. Then tell session MM <id> is complete. Its report: `.claude/state/sessions/NN/report.md`."

No mission → its move follows `.claude/rules/talking.md`.

## Never

Never write outside my folder.
