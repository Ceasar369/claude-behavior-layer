---
name: 0-session
description: Claims this session's number and names its tab, and routes the session family. "Start this session" means this skill, with or without a number.
allowed-tools: Read
argument-hint: "[NN] [one to three words naming the work, or keep] — omit NN for the lowest free side number; NN keep takes seat NN over: ends its session, keeps its folder and name"
---

# 0 — Session

This skill's work is done before you read this.

`.claude/hooks/0-session.py` claims the number, writes its record,
and sets the title.

Reaching this line means the hook did not fire. Report that, and stop.

## Its children

Each is typed by its own name. The hook routes none.

| Child | Its job |
|---|---|
| `session-handover` | Hands this seat to a fresh session |
| `session-resume` | Resumes any seat in a fresh successor |
| `session-launch` | Launches sessions or browser panes |
| `session-new` | Starts one new session, or one new team |
| `session-clone` | Makes a forked session a clone |
| `session-helper` | Starts one helper, then checks and stops it |
| `session-writer` | Starts one session that writes the words I agreed |
| `session-report` | Writes where this session's work stands |
| `session-message` | Types one paragraph into another session's pane |
| `session-chrome` | Clicks in my Chrome, in each profile the work needs |
