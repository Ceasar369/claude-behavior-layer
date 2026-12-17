---
name: session-new
description: Starts one new session, or one new team led by its own team lead, with my words and this session's work when there is some; it says them back before it works. "This is for another session" and "Start a team" mean this skill.
allowed-tools: Read, Glob, Grep, Write, Skill
argument-hint: "[my words for it, or a team's subject, or several] — omit for my last message"
---

# Session New

A team is one team lead on a free ten, and the sessions it launches there.

## A launched session says back what I asked

A launched session gets my words, says back what I asked in a few lines, then starts by itself, in the same turn. A team says back, then waits: its launcher confirms it in one line, once the say-back holds every instruction.

| Case | Session | Team |
|---|---|---|
| Seat | The next free number | `launch.py seat`, a free ten |
| Name | One to three words | The subject, ending in "team" |
| Message | My words, then the say-back line | Eight ordered parts, neighbours first |
| Confirm word | None: it starts by itself | "Confirmed. Plan." |
| Several at once, a group of flows included | Launch rows, each its own message | Rows with each team's seat |

Default: one session, one message, no brief.

## Step 1 — Take my words

An argument → it is my words.

No argument → my last message before this one.

My words ask for a team, like "Start a team" or "kick off a team" → the team case: Step 2. Two or more subjects → one team each.

Otherwise → Step 4.

## Step 2 — Team: find the seat, the subject and the neighbours

```
python3 .claude/tools/launch.py seat
```

It prints SS, the lowest free ten's seat. It says "No ten is free for a team lead." → say so in one line. Launch nothing. Stop.

Two or more teams → each takes a free ten, as `launch.py seat` judges one. Too few free → say how many fit, launch nothing, and stop.

The subject is my words, never an agenda item. Find the code or vault path my words point to. Name it. Read nothing else for it. An agenda item I named → its path goes in the message.

Read each `.claude/state/sessions/*0/stages.json`, and the `record.json` beside it. Its title and its missions' names give that team's subject. `knowledge/0010-playbook/0013-thinking/the-parts.md` names the parts. A team whose subject touches a part this subject touches is a neighbour.

## Step 3 — Team: its message's parts

One paragraph, as me. Its parts, in order, each only when it applies:

1. An agenda item I named: "Read the README in `<the item's folder>`, then `<the item's path>`: it only reminds me of this work, so look at the subject with me, never at the item."
2. The subject, in my words, with its path.
3. Each neighbour: "Session `<its seat>` leads a team on `<its subject>`, in `<the part>`, so read what your sessions would write before they write a file both could touch." A neighbour not launched yet is never named by its seat, as `session-launch` says under "Every message": "My team on `<its subject>` works in `<the part>`, so read what your sessions would write before they write a file both could touch."
4. "Be my team lead for it, with the skill 1-team: you lead a team of sessions that covers everything it needs, from clarification and prototyping to implementation and testing, until the finish list you agree with me is green."
5. A discovery I asked for: "Your first mission is discovery: one session finds out what I want and clarifies it with me."
6. My words name known parallel work: "Swarm it, as `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-swarming.md` says."
7. "Start by planning with me, each mission naming the missions it needs. As missions stop, we refine the plan together."
8. "Before planning, say back what you understood, with /clarify-understood. Plan once I confirm."
9. "Done when: I agree your finish list, and every line of it is green."

## Step 4 — Weigh what goes with them

My words alone → Step 5.

My words hand over this session's work too, its findings, its files, or my rulings, research or a thinking on a team's subject → Step 7.

## Step 5 — Write its message

One paragraph, as me. `.claude/rules/talking.md` rules its voice, under "Writing for another reader".

A session's holds my words, whole, and what you understood from me, with the context I gave. Its facts are my words. Nothing is read for them. It ends on its finish, as `session-launch` writes one under "Every message", taken from my words. Then: "Say back what you understood in a few lines, then start without waiting for me."

A team's is Step 3's parts.

## Step 6 — Launch it

A session:

```
python3 .claude/tools/launch.py session --name "<one to three words>" --message "<its message>"
```

A team:

```
python3 .claude/tools/launch.py session --number SS --name "<subject> team" --message "<its message>"
```

Add a flag only for what I named: `--number`, `--account`, `--model`, `--effort` or `--where`.

It prints the pane, then the number once the session holds its message.

Two or more at once → rows in `.claude/state/sessions/NN/launch.json`, as `session-launch` Step 4 writes them. A team's row takes `n`, its seat. A row carries no brief.

Go to Step 10.

## Step 7 — Clarify until I agree

Invoke `clarify-where-we-stand` on what goes with my words: the session's name, what is agreed, what comes next, what is open.

Ask in the body what I would add. The move is a Ruling: agree, and you launch it.

My feedback → rework it, and invoke `clarify-where-we-stand` again. Only my agree goes on.

## Step 8 — Launch it, then write its folder

Step 6's command, without `--message`. Never pass `--message` here.

It prints the pane, then its number once the session holds it. Write nothing in its folder before the number prints.

Its folder is `.claude/state/sessions/NN/brief/`, NN that number. `00-read-me.md` comes first. It says:

- What the folder is.
- The reading order, one line per file.
- "Nothing in this folder is a ruling unless it quotes one of mine. What I say in chat outranks it."

Then one short file per idea, numbered in reading order: `01-your-role.md`, or a team's `01-the-subject.md`.

A file from any folder in `.claude/state/sessions/` is copied into `.claude/state/sessions/NN/brief/sources/`. A vault or code file is named by its path, and never copied.

`.claude/rules/talking.md` rules the voice, under "Writing for another reader".

A wait the brief asks names a file or a step another session makes.

## Step 9 — Hand it the folder

A session:

```
python3 .claude/tools/panes.py say --to NN --line "Read .claude/state/sessions/NN/brief/ whole, 00-read-me.md first. Say back what you understood in a few lines, then start without waiting for me. Done when: <its finish, as Step 5 ends a message>"
```

A team: Step 3's parts, opening with "Read .claude/state/sessions/SS/brief/ whole, 00-read-me.md first."

```
python3 .claude/tools/panes.py say --to SS --line "<the message>"
```

It answers as `team-drive` Step 3 reads `panes.py say`.

## Step 10 — Say it

One session: "Session NN started." One team: "Team SS started, below me."

Rows: list them, one line each, its name and seat. Your move is "Action: press Launch on 1100."

## Step 11 — Confirm a team's say-back, and stop

A session starts by itself → stop here.

One team → run `python3 .claude/tools/transcript.py wait NN` in the background. Rows → my next message after my Launch press starts this step: `python3 .claude/tools/transcript.py wait SS TT …`, each row's seat.

Once it ends, read each say-back whole.

It holds my words → `python3 .claude/tools/panes.py say --to SS --line "Confirmed. Plan."`.

It misses my words → it comes to me. Your turn names what it missed, and your move asks my ruling.

## Never

Never research the problem or the subject. The new session, or team, does.

Never add a finding, a fix or a plan to my words.

Never type into a team after its first message, but to confirm its say-back.

Never write outside the new session's `brief/`.
