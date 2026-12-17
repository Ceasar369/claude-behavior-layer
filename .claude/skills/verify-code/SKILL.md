---
name: verify-code
description: Runs the tests of the code this session changed, and quotes each run.
allowed-tools: Read, Glob, Grep, Bash
argument-hint: "takes no words; tests what this session changed"
---

# Verify Code

## Step 1 — Read the protocol

Read `knowledge/0010-playbook/0015-coding/coding-protocols/protocol-testing.md`.

Its steps 4 to 6 are this skill's.

## Step 2 — List what changed

Your number, as `CLAUDE.md` defines it.

Run `python3 .claude/tools/coder-check.py open NN`.

Add each file under `.claude/tools`, `.claude/hooks` or `.claude/lib` this session changed.

Nothing listed → say "Nothing changed", and stop.

## Step 3 — Run the tests

| What changed | Its run |
|---|---|
| A file under `.claude/tools`, `.claude/hooks` or `.claude/lib` | `python3 .claude/tools/tool-tests.py run`, with each file changed |
| Any other code | Each test file changed, and each one reading what changed, through its package's `test` script |

Then pass your kind's gate once, as `knowledge/0010-playbook/0015-coding/the-stack/the-tools.md` names it.

## Step 4 — Read the result

A failed test stops there. Quote its failing run.

All green → quote each passing run.

## Never

Never write a test, or loosen one.
