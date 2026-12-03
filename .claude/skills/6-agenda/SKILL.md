---
name: 6-agenda
description: Calls the one agenda skill my words need, once my agenda's rules are read. "My agenda …" means this skill.
allowed-tools: Read, Skill
argument-hint: "[what I dictate, or an item] — omit to see the order"
---

# 6 — Agenda

A router. Only it combines its children. A child never calls another.

## Step 1 — Only when I name it

Run only as "Who opens it" in `.claude/state/agenda/README.md` says.

## Step 2 — Read the agenda folder

Read `knowledge/0010-playbook/0016-agenda/agenda-MOC.md` and `knowledge/0010-playbook/0016-agenda/the-agenda-axioms.md`.

The axioms hold for this whole turn.

Read `knowledge/0010-playbook/0016-agenda/agenda-protocols/agenda-protocols-MOC.md`.

A line matching my words → read that protocol, and follow it.

## Step 3 — Call its child

Invoke `agenda-write` with the `Skill` tool, passing my words: what I dictate, the order, or where an item stands.

## Never

Never write my agenda here.
