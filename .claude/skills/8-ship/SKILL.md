---
name: 8-ship
description: Commits the project's branch, and pushes on the word push.
allowed-tools: Read
argument-hint: "push, or push now on my word — omit it to commit only"
---

# 8 — Ship

This skill's work is done before you read this.

A session's work is saved twice alone: at its stop, by `9-stop` itself, and before a push. No session calls this mid-work.

`.claude/hooks/8-ship.py` does it, typed one of four ways:

| Typed | Its case |
|---|---|
| `/8-ship` | On my word. Saves this session's work. Behaviour and almanac publish. |
| `/8-ship push` | Saves, then goes to GitHub at once. This Mac's own checks run beside GitHub's. A green push deploys by itself. |
| `/8-ship push now` | The same, past the four holds. My word alone. A green push deploys by itself. |
| `/8-ship NN` | Also saves idle session NN's files, when a push needs them. |

Reaching this line means the hook did not fire. Report that, and stop.

## Its children

Each is typed by its own name. The hook routes none.

| Child | Its job |
|---|---|
| This project's own deploy | Sends one saved commit to its server |
