---
name: 4-prototype
description: Prototypes what I cannot yet picture, one generation of variations at a time. "Prototype …" means this skill.
allowed-tools: Skill, Read, Glob, Grep, Bash
argument-hint: "[words — what to prototype, or my feedback on it, with glance, compare or full to set its level · your pick · lock in g2/v3, or g2/v3 · A: look 1 · B: open · save it for later · continue login-form · remove] — omit to go on with this session's prototype"
---

# 4 — Prototype

A router. It prototypes what I am unsure of, in generations, until I lock one in.

Only this router combines the children. A child never calls another.

## Step 1 — Know my subject

My page is 1100's, framed in my hub while I hold a subject not locked in. Every other subject shows on 1400's library. `.claude/lib/prototypes.py` holds both addresses.

Run `python3 .claude/tools/prototype.py status NN`. Act on what it prints, by this table. Every prototype skill's Step 1 follows it.

| It prints | Do |
|---|---|
| A subject and a port | Go on |
| No number | Run `0-session` |
| No prototypes app | Say its line, and stop |
| The app down | `00-sessions-dashboard` brings band 00 up |
| No subject | A new subject, in `prototype-generation`. Any other skill says so, and stops |

In this router, a row that does not stop goes on to Step 2. Step 3 routes a session with no subject.

## Step 2 — Read the prototyping folder

My words start one part alone, like a button → read nothing here. Its `start` command prints what it needs.

Anything else → read `knowledge/0010-playbook/0014-prototyping/prototyping-MOC.md` and `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md`.

## Step 3 — Route

- My words keep this prototype for later → Step 8.
- My words continue a prototype by its name, or name none → Step 9.
- No subject, and my words name something to prototype → Step 4.
- My words name a variation, like `g2/v3` or `g2/v3 · A: look 1 · B: open`, with or without a note after a dash → Step 5.
- My words delete this prototype → Step 6.
- My words ask for your pick → Step 7.
- My words say "with Codex" → Step 10.
- My words ask you to understand something → say it back, through `clarify-understood`. Build nothing.
- Otherwise my words are feedback on this session's subject → Step 4.

## Step 4 — Make the next generation

Invoke `prototype-generation` with my words, and `then: /4-prototype`. Pass a level only when my words name one.

## Step 5 — Lock one in, or ask again

My words name a variation. A variation with groups of looks comes with each group's pick: `g2/v3 · A: look 1 · B: look 4`. A group with no pick reads `B: open`.

- A note after the dash asks for a change → Step 4, with the variation as its source and the note as my words. A note holding pointed parts or hand edits, like `[the Example card · .pt-example] background surface`, is such a note: each hand edit is my words, exactly.
- The variation holds no groups, or every group names its look → invoke `prototype-lock-in` with the variation and the looks I named. A note that asks for nothing rides on the lock-in. Then invoke `prototype-rules`.
- The note reads `I lock it in; this is my lock-in` → after the lock-in, mark each mission objective waiting on it, as `knowledge/0010-playbook/0011-teams/the-mission-rules.md` rules, under Objectives. No clarify wave asks it again.
- A group reads `open` → Step 4, with the variation as its source. The looks I picked stay. Each open group's looks are asked again.

## Step 6 — Delete the prototype

Invoke `prototype-remove` with this session's subject.

## Step 7 — Give your pick

Invoke `prototype-pick`, with the generation I name, or none.

## Step 8 — Save it for later

Invoke `prototype-save`. Say what it printed.

## Step 9 — Continue one

Invoke `prototype-continue` with the prototype's exact kebab name, or none when my words name none. Say what it printed.

It took the prototype → go on with my words' rest, if any, as feedback: Step 4.

## Step 10 — Next round, with Codex

Follow `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-an-outside-ai.md`, under "With Codex": you launch Codex, keep your seat, and stand behind it.

Its message names the subject and the rulings to read, carries my words for the round, and has it run this skill on them at once.

## Never

Never keep a variation on your own.
