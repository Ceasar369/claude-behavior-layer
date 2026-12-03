---
name: another-team
description: Starts one new team on my subject, led by its own team lead, with this session's work when there is some. "Start a team" or "kick off a team" means this skill.
allowed-tools: Read, Glob, Grep, Write
argument-hint: "[my words: the subject, or several subjects] — omit for my last message"
---

# Another Team

A team is one team lead on a free ten, and the sessions it launches there.

## Step 1 — Take my words

An argument → it is my words.

No argument → my last message before this one.

Two or more subjects → one team each.

## Step 2 — Find the seat

```
python3 .claude/tools/launch.py seat
```

It prints SS, the lowest free ten's seat.

It says "No ten is free for a team lead." → say so in one line. Launch nothing. Stop.

Two or more teams → each takes a free ten, as `launch.py seat` judges one. Too few free → say how many fit, launch nothing, and stop.

## Step 3 — Name the subject

The subject is my words, never an agenda item.

Find the code or vault path my words point to. Name it. Read nothing else for it.

An agenda item I named → its path goes in the message.

## Step 4 — Find the neighbours

Read each `.claude/state/sessions/*0/stages.json`, and the `record.json` beside it.

Its title and its missions' names give that team's subject.

`knowledge/0010-playbook/0013-thinking/the-parts.md`, when it exists, names the parts.

A team whose subject touches a part this subject touches is a neighbour.

## Step 5 — Weigh what goes with my words

This session holds my rulings, research or a thinking on the subject → a brief goes with it. Go to Step 7.

My words alone → Step 6.

## Step 6 — Write the message, and launch

One paragraph, as me. `.claude/rules/talking.md` rules its voice, under "Writing for another reader".

Its parts, in order, each only when it applies:

1. An agenda item I named: "Read the README in `<the item's folder>`, then `<the item's path>`: it only reminds me of this work, so look at the subject with me, never at the item."
2. The subject, in my words, with its path.
3. Each neighbour: "Session `<its seat>` leads a team on `<its subject>`, in `<the part>`, so read what your sessions would write before they write a file both could touch." A neighbour not launched yet, like a team whose row waits on the same page, is never named by its seat, as `launch` says under "Every message": "My team on `<its subject>` works in `<the part>`, so read what your sessions would write before they write a file both could touch."
4. "Be my team lead for it, with the skill 1-team: you lead a team of sessions that covers everything it needs, from clarification and prototyping to implementation and testing, until the finish list you agree with me is green."
5. A discovery I asked for: "Your first mission is discovery: one session finds out what I want and clarifies it with me."
6. My words name known parallel work: "Swarm it, as `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-swarming.md` says."
7. "Start by planning with me, each mission naming the missions it needs. As missions stop, we refine the plan together."
8. "Before planning, say back what you understood, with /clarify-understood. Plan once I confirm."

One team:

```
python3 .claude/tools/launch.py session --number SS --name "<subject> team" --message "<the message>"
```

Its name is one to three words, ending in "team".

Two or more teams → rows in `.claude/state/sessions/NN/launch.json`, as the skill `launch` Step 4 writes them. Each row takes `n`, its seat. A row carries no brief.

Go to Step 9.

## Step 7 — Launch it, then write its brief

```
python3 .claude/tools/launch.py session --number SS --name "<subject> team"
```

Never pass `--message` here.

It prints the pane, then SS once the session holds it. Write nothing in its folder before SS prints.

Write its brief as `another-session` writes one, in `.claude/state/sessions/SS/brief/`, with `01-the-subject.md` as its first idea.

Every fact comes from a file opened this session, or from my words.

## Step 8 — Hand it the brief

The message is Step 6's parts, opening with: "Read .claude/state/sessions/SS/brief/ whole, 00-read-me.md first."

```
python3 .claude/tools/panes.py say --to SS --line "<the message>"
```

It prints the pane id: typed. A note opening "Typed" names a busy reader: typed too, never again. Nothing printed → `.claude/skills/session-control/SKILL.md` Step 2 holds what follows.

## Step 9 — Say it, and stop

One team: one line. "Team SS started, below me."

Rows: list them, one line each, its name and seat. Your move is "Action: press Launch on 1100."

## Step 10 — Confirm its say-back

`.claude/skills/another-session/SKILL.md`, under "A launched session says my words back", holds the rule.

One team → run `python3 .claude/tools/transcript.py wait SS` in the background.

Rows → my next message after my Launch press starts this step. Run `python3 .claude/tools/transcript.py wait SS TT …` in the background, each row's seat.

Once it ends, read each say-back whole.

It holds my words → confirm it: `python3 .claude/tools/panes.py say --to SS --line "Confirmed. Plan."`

It misses my words → it comes to me. Your turn names what it missed, and your move asks my ruling.

## Never

Never type into a team after its first message, but to confirm its say-back, at Step 10.

Never research the subject. The team does.

Never decide discovery for it. Name one only when I asked for it.

Never add a finding, a fix or a plan to my words.
