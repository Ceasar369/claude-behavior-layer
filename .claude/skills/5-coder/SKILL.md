---
name: 5-coder
description: Points this session to what it must know for the code in hand, general first, then its layer's, and codes by the protocol that matches. "Code …" means this skill.
allowed-tools: Read, Glob, Grep, Skill
argument-hint: "[the code to write] — omit for the code in hand"
---

# 5 — Coder

A router. It picks the coder for the code in hand, runs it, then has the code verified.

## Step 1 — Pick the coder

Each folder the code touches picks one coder. `knowledge/0010-playbook/0019-targeted/the-map/the-repository.md` names each folder.

| Code | Coder |
|---|---|
| Under `.claude/`, or `CLAUDE.md` | `coder-behaviour` |
| What a person sees: a frontend's route, or a docs page | `coder-screen` |
| Any other: a route, a subject, a migration, a server | `coder-backend` |

A change touching two kinds runs both coders, in turn.

Before writing, run `python3 .claude/tools/rule-table.py <the path the code sits in>`, and read its rows: each is a rule something enforces there.

The code changes a page I see, 1100's included, whose look I have not settled, and was asked in words → `4-prototype` first, by What A Person Sees. Code its winner. A look borrowed from another page is settled.

A winner's builder is marked by code: its lock-in, my words, or a mission naming its file. No commit deletes it: once all of it is live, its builder runs `prototype-remove` on it. A plan's shared winner goes with its last mission.

## Step 2 — Run each coder

Call it through Skill. It loads its own protocols, then codes by them.

On no plan, this build holds a standing grant: three agents at once on Sonnet, and two helpers through `session-helper`. A mission's or a brief's grant replaces it. Your turn prices what you launch, in one line, and never waits on me for it.

Before the first edit, split the ripple map's file list, as `.claude/rules/thinking.md` maps it. Never map each edit. Split only when it ends the job sooner: a short list never splits.

- An agent takes a file list and one rule.
- A piece sharing no file with yours goes to a helper.
- The rest you write yourself.

Your turn lists each piece, one line each.

## Step 3 — Verify it

Call `6-verify`, through Skill. It runs the code's tests, then checks the vault and the docs against it.

A red stops the work there.

The code changed anything 1100 draws → 1100 restarts itself within seconds, once the new code loads. `00-sessions-dashboard` with `status` says when it kept its old code instead. That is a failing step.
