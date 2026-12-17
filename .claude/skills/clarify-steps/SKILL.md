---
name: clarify-steps
description: Lays out what happens next, in order, every step with its owner. "Next steps" means this skill.
allowed-tools: Read, Glob, Grep
argument-hint: "[the scope] — omit for the work in hand"
---

# Clarify Steps

Every step answers the five Ws of the thinking axioms.

## Step 1 — Ground it

Read the state the steps come from. The conversation, my folder, the code.

## Step 2 — Find every step

A step is one action someone takes. Never a choice.

An item I have not ruled on is a step of mine.

## Step 3 — Give each step one owner

Four owners, labelled as you speak to me. Never a fifth.

- **You** — me. An act only I can take.
- **Me** — this session, and every agent it spawns.
- **Session NN** — another running session, by its number.
- **New session** — one not started yet.

Me when this seat holds the work, uncompacted since, or its skill keeps that work in its seat. Otherwise a new session.

Never "we". Never blank. An agent is never an owner.

A session's number comes from its record, `.claude/state/sessions/NN/record.json`.

## Step 4 — Say why, or say how it is checked

A step of mine says why it is mine.

A ruling, a fact only I hold, or an act only my hands can take.

None applies → the step is not mine.

Every other step says how it is checked.

## Step 5 — Order by real dependency

A step sits after what it needs. Never invent an order.

A step that waits names what it waits on, as `.claude/skills/clarify-items/SKILL.md` Step 2's wait rule says. It goes on the last line.

A step waiting on another session, or on something missing, is checked now, as `.claude/rules/thinking.md` says, under "A neighbour is not a block".

A step waits only on a named step or session. Never on later.

## Step 6 — What I type follows its owner

Never ask me how. It follows from the owner.

- **Me** → you do it. Nothing to type.
- **Session NN** → mine to send. Its words sit under its step, as a hand-off, "Send to session NN."
- **New session** → its row on my launch page, as `session-launch` Step 4 writes it. My press launches it.
- **You** → a ruling, or an act for my hands. Nothing to type.

## Step 7 — Render what I do now, then one line of what comes later

A step that can start now is one line, plus its why or its check. Five at most, the ones that free the most work first.

Each session shows once. All I send it now is one message.

Every other step folds into one last line, opening "Later:", in order, with no message and no check. Each comes back as a step once it can start.

```
1. **You** — Rule how slice one splits.
   A ruling is yours alone.
2. **Me** — Think the building blocks through with you.
   Done when every block has agreed items.
Later: a new session writes the agreed vault changes, after step 2.
```

A step with something I type or paste carries it right under it, between markers.

Nothing is on me → one line above the list: "Nothing is on you."

A change that reaches other sessions ends on one step of mine, as `.claude/rules/talking.md` rules it, under "One way to reach another session".

What nobody can move sits below the list, under **Blocked**, with why.

Nothing blocked → no **Blocked**.

## Never

Never show the five questions. Only their answers, inside the step.

Never explain here. Which shape explains follows `.claude/skills/2-clarify/SKILL.md`, under "Read what I asked for".

Open rulings it meets follow `.claude/skills/2-clarify/SKILL.md`, under "Open rulings a shape meets".

Never split the list by owner.

Never invent a step to fill the list.
