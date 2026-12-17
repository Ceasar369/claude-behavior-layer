---
name: agenda
description: Writes my agenda as I dictate it, and says its order or where an item stands. "My agenda …" means this skill.
allowed-tools: Read, Bash, Skill
argument-hint: "[what I dictate, or an item] — omit to see the order"
---

# Agenda

My agenda is `.claude/state/agenda/`. It holds only the items I put there, and what waits on what. No flow sits in it.

## Step 1 — Only when I name it

Run only as "Who opens it" in `.claude/state/agenda/README.md` says.

## Step 2 — Read it

Read `knowledge/0010-playbook/0016-agenda/agenda-protocols/protocol-agenda.md`.

Run `python3 .claude/tools/agenda.py list`. It is the agenda whole.

Read `.claude/state/agenda/README.md`. Its note's shape is the standard.

## Step 3 — Do what my words ask

**I dictate.** A new item, a change, a link, a rename, or an item dealt with.

Write it at once, in my words, with the verbs below.

Its What takes the README's shape.

Pick its action and size from my words, and say them in your turn.

Anything beyond my words, a link I did not name or a Why, comes to me first.

**I ask the order.** Say it in plain words, topic by topic. First what can start now, then what waits on what.

**I ask where an item stands.** Run `python3 .claude/tools/agenda.py where ITEM`, and say its answer in plain words.

**I ask the almanac redrawn.** Call `verify-almanac`, through Skill.

## The verbs

`python3 .claude/tools/agenda.py -h` names each verb, with its arguments.

Each runs as `python3 .claude/tools/agenda.py <verb> …`.

A refused write goes to me, its sentence whole.

Once written, name each item the tool says moved.
