---
name: 7-behaviour
description: Finds what my latest behaviour changes missed, against my own rules, and routes my behaviour's family. Runs only when I say it. "Run the doctor" means this skill.
allowed-tools: Read, Glob, Grep, Agent, Skill, Bash
argument-hint: "[NN ...] — only what those sessions wrote · all — every layer file, audited whole · a child's job — that child runs; omit for everything changed since the last checkup"
---

# 7 — Behaviour

A router. Bare, it runs the doctor: Steps 1 to 7.

My words name a child's job → call that child through Skill, and stop.

| Child | Its job |
|---|---|
| `behaviour-review` | Sorts what my next export carries to my layer |
| `behaviour-send` | Sends a project's fix back to the layer's builder |
| `behaviour-update` | Brings the public layer's newest version into a project |
| `behaviour-skill` | Writes a new skill to this layer's standard |
| `behaviour-lead` | Thinks each behaviour fix through with me, and sends it to a fresh session |

## Step 1 — Know my number

No number → run `0-session` first, then go on.

## Step 2 — Open the checkup

```
python3 .claude/tools/behaviour-doctor.py open NN [SS ... | all]
```

NN is my number. SS are the sessions I named, if any. `all` audits every layer file.

It writes `.claude/state/sessions/NN/doctor/`, and prints the window, its writers, what sessions used, and my feedback's counts.

No file changed, and no feedback → go to step 5.

## Step 3 — Send the checkers

Every checker goes with `model: sonnet`.

Before sending any agent, say their number and models in one line.

Read my feedback: one `general-purpose` agent per ten files in `.claude/state/sessions/NN/doctor/feedback/`. Each returns every correction of mine, its quote, and the rule that should have held, with file and line.

Audit what changed, by the window's size:

| Window files | Who audits |
|---|---|
| Ten or fewer | One `general-purpose` agent runs every slice |
| Eleven to forty | One `general-purpose` agent per slice, in the background. Within `.claude/rules/thinking.md`'s cap |
| Over forty, or `all` | A team, through `session-new`. Its brief is the doctor's folder. Its missions are one family each, listed from the layer's folders by `ls`. Each mission writes one report. Its missions grant no agents: each mission reads its own slices itself |

The slices:

- Rulings and Unheeded, over at most three transcript copies each.
- Repeats.
- Protocol.
- Ripple and Conflict.

No transcript copy → no Rulings and Unheeded checker.

Each prompt says: read `.claude/state/sessions/NN/doctor/brief.md` first and follow it, then names its slices and its copies. Nothing else.

## Step 4 — Refute the batch

Write every finding returned into `.claude/state/sessions/NN/doctor/candidates.md`, each under an id.

None → go to step 5.

Send one `general-purpose` agent, with `model: opus`. Its prompt says: you are the refuter, read `.claude/state/sessions/NN/doctor/brief.md` and follow its refuter section.

Drop every finding it disproves.

Each survivor then takes its cause: the rule held and was skipped, it held and misled, or no rule exists for the kind.

## Step 5 — Close the checkup

```
python3 .claude/tools/behaviour-doctor.py close NN
```

## Step 6 — Bring me the bundles

None survives → say "Nothing found".

Otherwise, group the surviving findings into bundles, by the files they touch.

Run `clarify-items`, one item per bundle, five at most per round. The rest wait, in order.

Each bundle takes three parts, in plain words, each under its bold label.

- **What's wrong.** Each rule, quoted, and what breaks it, with its cause.
- **In practice.** What goes wrong today, or that nothing does yet.
- **My fix.** The exact change, with the words it writes.

What's wrong and In practice fill `today`. My fix fills `decision`.

Name the files. Line numbers only where they help me find a line.

Then one line: what it cost, each agent's tokens and the total.

Each one I agree goes into `.claude/state/sessions/NN/doctor/agreed.md`, with its fix.

## Step 7 — One document per bundle

For each bundle I agree, write one document through `clarify-document`.

Then one coding session builds each, through `session-new`.

## Never

Never edit a file the checkup read. The doctor writes only in `.claude/state/sessions/NN/doctor/` and `.claude/state/behaviour-doctor/`, and its rounds through `.claude/tools/clarify-page.py`.
