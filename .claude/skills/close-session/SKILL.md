---
name: close-session
description: Closes a session this one drives, once its work is finished, with no word of mine.
allowed-tools: Read
argument-hint: "NN — the session to close; without it, nothing closes"
---

# Close Session

This skill's work is done before you read this.

`.claude/hooks/close-session.py` does it, through `successor.py close`. Its answer is the tool's own lines: say them as they read.

Reaching this line means the hook did not fire. Report that, and stop. Nothing closed.

## How a session ends

A session ends another through `close-session`, unless a row below names another way.

A `close-session` end keeps the report and the transcript first.

| Case | It ends through | It keeps |
|---|---|---|
| A full drive's session | `close-session` | The report and the transcript |
| A partial drive, its close agreed | `close-session` | The report and the transcript |
| My words naming the session | `reaper` | Nothing: its folder is deleted |
| A gone session, no Claude left | `reaper` | Nothing: its folder is deleted |
| A close refused over a typed line alone, no word of mine, its work checked | `reaper`, run by the session driving it, unasked | What the refusal kept |
| This session itself | `9-session-stop` | — |

Default: `close-session`.
