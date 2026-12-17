---
name: 6-verify
description: Checks what is already built, our code, our docs and our app; bare, it runs the checks this session's change needs. "Verify …" means this skill.
allowed-tools: Read, Bash, Skill
argument-hint: "[nothing — the checks this session's change needs · a child's job, in my words — that child alone]"
---

# 6 — Verify

A router. Each child holds one thing against its judge.

My words name a child's job → call that child through Skill, and stop.

| Child | It checks | Its judge | It runs |
|---|---|---|---|
| `verify-code` | The code this session changed | Its tests | Bare |
| `verify-almanac-touched` | The almanac's flows citing what this session changed | Its own change | Bare |
| `verify-docs` | The vault, the docs and code comments | The code as changed | Bare |
| `verify-almanac` | The almanac's flows | The code | On my word alone |
| `verify-security` | Our code | Known attacks | On my word alone |
| `verify-sandbox` | My app on my server | One whole job | On my word alone |
| `verify-walk` | My app, on my local sites | One almanac walk, taken whole | On my word alone |

## Step 1 — Verify the code

Call `verify-code`, through Skill.

A red stops the work there.

## Step 2 — Verify the touched flows

Call `verify-almanac-touched`, through Skill. It reads the files `verify-docs` then closes, so it runs first.

## Step 3 — Verify the words

Call `verify-docs`, through Skill.

## Never

Never check `.claude/`, or the playbook outside its stack: they go to `7-behaviour`.
