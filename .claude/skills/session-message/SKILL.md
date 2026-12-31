---
name: session-message
description: Types one paragraph into another session's pane, as me. Any words of mine asking to message, tell or send, like "Tell session 2 to …" or "send it", mean this skill, never SendMessage.
allowed-tools: Read, Glob, Grep
argument-hint: "NN [what to say] — NN is the session number; omit what to say for my last message"
---

# Session Message

## Step 1 — Take the target

The first word is a session number.

The rest is what I want said.

No rest → my last message before this one.

Urgent work goes straight to the session that acts, naming its file. Never through a relay.

A team with an advisor hears through that advisor alone. No other session types into its lead.

When the session that acts is an advised team's lead, urgent work goes to its advisor.

A drive's own chain stays exempt: a driver and its thinker keep typing into its leads.

Helpers launched together never message the session they work for: `team-drive` rules how they tell it, under "Helpers launched together".

A message to a busy session carries no deadline.

## Step 2 — Write it

`.claude/moments/writing.md` rules the
voice, under "Writing for another reader". Follow it.

One paragraph, no line break.

Carry no copy markers.

A message asking a lead for sessions names how many, each seat with its work in one line, and the seats left free.

Name what the reader does first, then what it needs to know.

### My words, tidied lightly

Keep my sentences, my meaning and my doubts. Never rewrite them whole.

Fix dictation slips, grammar and usual mistakes.

Name each skill by its exact name.

A slip that could change my meaning → ask me first, in one line. Then send.

### Ending another session

`.claude/skills/9-stop/SKILL.md`, under "How a session ends", holds how one session ends another.

### A change reaching a group of my flows goes to its advisor alone

`knowledge/0010-playbook/0018-advising/advising-protocols/protocol-advising-a-group-of-flows.md`, under "A change", holds the rule.

## Step 3 — Type it in

```
.claude/tools/panes.py say --to NN --line "<the paragraph>"
```

It types the paragraph and presses return. It sends.

`.claude/skills/team-drive/SKILL.md` Step 3 reads what `panes.py say` prints.

## Step 4 — Report

Read the target's turns: `python3 .claude/tools/transcript.py new NN`.

The paragraph shows there once → it landed.

Not there, and the target is working → say it is queued, unproven.

Say which session it reached, and quote nothing back.

Gone → say so, and hand me the paragraph instead: "Send to session NN.", above a copy block.

## Never

Never hand me a draft while its session runs. `panes.py say` types it at once, even when I typed there lately.

A message I want to read first is a hand-off in chat: "Send to session NN.", above a copy block. My next "send it" sends that draft unchanged, by Step 3.

Never send to my own number.
