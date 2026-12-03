---
name: 2-clarify
description: Calls the one clarify shape that answers my ask. "Clarify …" means this skill.
allowed-tools: Skill, Read
argument-hint: "[the subject, the decisions, or the work ahead] — omit for my last message"
---

# 2 — Clarify

One door to every clarify shape. It writes one answer of its own: a word's one line.

Only this router combines them. A clarify skill never calls another.

## Step 1 — Read the clarifying folder

Read `knowledge/0010-playbook/0012-clarifying/clarifying-MOC.md` and `knowledge/0010-playbook/0012-clarifying/the-clarifying-axioms.md`.

The axioms hold for the shape this turn calls.

Read `knowledge/0010-playbook/0012-clarifying/clarifying-protocols/clarifying-protocols-MOC.md`.

A line matching this exchange → read that protocol, and follow it.

## Step 2 — Read what I asked for

Whether you understood my message → `clarify-understood`.

I'm lost in the work → `clarify-full-picture`.

Where we stand → `clarify-summary`.

Every item I accepted in a session's waves, recapped → `clarify-recap-items`.

A thing to understand → the smallest shape that holds it:

| I stopped at | It takes |
|---|---|
| One word | One line in chat, written here, as `.claude/rules/talking.md` "Defining a named thing" says |
| One idea, or a few building | Explaining items on my page, `clarify-items` Step 4b |
| A subject whole, or one I send | `explanation-document` |

Default: explaining items.

A set of things to decide → `clarify-items`.

What my message leaves undecided, before the work starts → `edge-cases`.

What happens next, and in what order → `clarify-steps`.

Call the one shape that answers my ask. The rest wait for it.

Unclear → a thing to understand, at its default.

## Step 3 — Call it

My ask needs more than one → the first of: understood, edge cases, full picture, summary, recap, explain, items, steps.

Name it, in one line. Then invoke it with the `Skill` tool.

The rest follow my answer, one per turn. My next message rules → carry that ruling first. Then invoke `2-clarify` again with the `Skill` tool, on the rest of my ask. Never only name it.

## Open rulings a shape meets

A shape meeting open rulings lists them, then ends. `clarify-items` comes next.

| It meets | It does |
|---|---|
| Two or more open | Its Your move reads "Ruling: lay these N questions out as items.", N their number |
| One open | Its Your move asks it |
| One it would open itself | Never: that is `clarify-items`' round |

## Never

Never write an answer here, but a word's one line.

Never call two in a turn.
