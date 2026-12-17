---
name: session-handover
description: Hands this session's seat to a fresh session, which takes its number, name and folder, and closes this pane. "Hand over" means this skill.
allowed-tools: Read, Write, Skill
argument-hint: "[account A] [model M] [effort E] — the successor's; a model or effort left out keeps what this seat was named, else System's; system takes System's"
---

# Session Handover

## Step 1 — Know my number

No `record.json` in `.claude/state/sessions/NN/` → run the skill `0-session` first, then go on.

My name, in `record.json`, ends in `advisor` → say "An advisor never hands over. Say: start a fresh advisor." Then stop.

## Step 2 — Let my work end

An agent or a background task of mine still running → wait until it ends.

## Step 3 — Write my report

Invoke `session-report` with the `Skill` tool. Its args are `handover`, and nothing else. Then go on, in the same turn.

## Step 4 — Save, then hand over

Invoke `session-resume` with the `Skill` tool. Its args are NN, then the words I typed after `/session-handover`, if any. Nothing else.

It answers in one line. A line without "successfully" → say that line, and stop. Step 5 never runs then.

## Step 5 — Say it

One line: "My successor takes my seat now. This pane closes."

## Never

Never run `/9-stop`.

Never write in my folder, but that report.
