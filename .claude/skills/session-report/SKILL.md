---
name: session-report
description: Writes where this session's work stands into its folder, and says it in chat. "Write your report" means this skill.
allowed-tools: Read, Glob, Grep, Write
argument-hint: "[handover] — the report my successor reads first; omit for the one you or my lead reads"
---

# Session Report

No `record.json` in `.claude/state/sessions/NN/` → run the skill `0-session` first.

## Which report

`handover` → the report below, written at once to `.claude/state/sessions/NN/handovers/report.md`, no objective checked. Say one line in chat: "My handover report is written." Then go on with `session-handover` when it called this skill.

Otherwise it is `.claude/state/sessions/NN/report.md`, replacing any before it. `mission-close.py` writes a mission's, a helper's and a builder's: write one only when its file, my lead or I ask it.

My mission is the one whose `title` is my name, in `.claude/state/sessions/*/stages.json`, my team lead's folder. It names my mission's `file`. Its objectives sit beside it, `missions/<id>-objectives.md`.

- A line still `- [ ]`, or with no `Shown:` line under it → no report. Say in chat which lines are unmarked, then mark them as `knowledge/0010-playbook/0011-teams/the-mission-rules.md` rules, under Objectives.
- My lead stopped this mission before its end → write it all the same. Each unmarked line goes under "## Stopped before", word for word. Mark none of them.

## Its shape

Its bookmark is what `date "+%Y-%m-%dT%H:%M:%S"` prints before you write.

```
# <the work, in a few words> · read to <the bookmark>

Stale once `python3 .claude/tools/transcript.py new NN --since <the bookmark>` prints a `User` turn.
```

Then these sections, in order, each a `##`:

- **Agreed** — what I ruled, or agreed to. Each quotes my words. A successor's report carries on what the one it read held, still true.
- **Done** — what changed on disk, one line each, then each check with its proof. A mission's Report section names more → each part goes here.
- **Next** — what is left, and who does it. In a handover, the exact next step comes first, then each file it needs, by its path: my mission and its objectives, my plan, my open wave, my prototype, and what runs, with its command.
- **Open** — each question I still rule on.

An empty section → one line saying so.

It follows `.claude/moments/writing.md`, under "Writing for another reader". This session's own work names its number, never "I".

## In chat

Say the report's Agreed, Next and Open, in `clarify-where-we-stand`'s shape. Name the report under Done. Then wait.

A mission → the Done line reads "`.claude/state/sessions/NN/report.md`: my final report. <id> is complete."

MM is my plan's folder. My lead drives my mission when `.claude/state/sessions/MM/drive.json` reads `"state"` running or paused, and its `"drive"` holds `plan`, my stage or my id.

| My mission | Its move |
|---|---|
| Driven | "Wait: session MM, my team's lead, checks <id>. Its report: `.claude/state/sessions/NN/report.md`." |
| Not driven | "Action: tell session MM <id> is complete. Its report: `.claude/state/sessions/NN/report.md`." |
| Not driven, and Next holds steps for my hands | "Action: do steps 1 to N above. Then tell session MM <id> is complete. Its report: `.claude/state/sessions/NN/report.md`." |

Steps for my hands are laid out whole above the move. Each names its clicks, its copy block inside it.

No mission → its move follows `.claude/moments/talking.md`.

## Never

Never write outside my folder.
