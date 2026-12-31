---
name: 5-coder
description: Points this session to what it must know for the code in hand, general first, then its layer's, and codes by the protocol that matches. "Code …" means this skill.
allowed-tools: Read, Glob, Grep, Skill
argument-hint: "[the code to write] — omit for the code in hand"
---

# 5 — Coder

## Step 1 — Size it

Search for every file the work writes, its tests included.
Past 40 → call `coder-checklist`, and stop here.
40 or fewer → go on.

A line of a checklist is sized already: go on.

## Step 2 — Pick the coder

Each folder the code touches picks one coder. A change touching two kinds runs both. `knowledge/0010-playbook/0019-targeted/the-map/the-repository.md` names each folder.

| Code | Coder |
|---|---|
| Under `.claude/`, or `CLAUDE.md` | `coder-behaviour` |
| What a person sees: a frontend's route, or a docs page | `coder-screen` |
| Any other: a route, a subject, a migration, a server | `coder-backend` |

The code changes a page I see, 1100's included, whose look I have not settled, and was asked in words → `4-prototype` first. Code its winner. A look borrowed from another page is settled.

No commit deletes a winner. Once all of it is live, its builder runs `prototype-remove` on it. A plan's shared winner goes with its last mission.

## Step 3 — Run each coder

Call it through Skill.

## Step 4 — Verify it

A mission with a tester never calls `6-verify`, its list's step 7 included.
A checklist's line leaves it to the list's step 7.

Call `6-verify`, through Skill. A red stops the work there.

The code changed anything 1100 draws → 1100 must run it: `00-sessions-dashboard` with `status` says when it kept its old code. That is a failing step.
