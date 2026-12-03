---
name: message
description: Types one paragraph into another session's pane, as me. "Message session 2 to …" means this skill, never SendMessage.
allowed-tools: Read, Glob, Grep
argument-hint: "NN [what to say] — NN is the session number; omit what to say for my last message"
---

# Message

It carries my authority.

## Step 1 — Take the target

The first word is a session number.

The rest is what I want said.

No rest → my last message before this one.

Urgent work goes straight to the session that acts, naming its file. Never through a relay.

A team with an advisor hears through that advisor alone. No other session types into its lead.

When the session that acts is an advised team's lead, urgent work goes to its advisor.

A drive's own chain stays exempt: a driver and its thinker keep typing into its leads. So does a walk's, as `knowledge/0010-playbook/0017-walking/walking-protocols/protocol-my-walk.md` rules.

Helpers launched together never message the session they work for: `session-control` rules how they tell it.

A message to a busy session carries no deadline.

## Step 2 — Write it

`.claude/rules/talking.md` rules the
voice, under "Writing for another reader". Follow it.

One paragraph, no line break.

Carry no copy markers.

Name what the reader does first, then what it needs to know.

### My words, tidied lightly

Keep my sentences, my meaning and my doubts. Never rewrite them whole.

Fix dictation slips, grammar and usual mistakes.

Name each skill by its exact name.

A slip that could change my meaning → ask me first, in one line. Then send.

- ❌ "Run the clarify thing on wave 4." I had dictated "the clarify items skill".
- ✅ "Run `clarify-items` on wave 4."

### Ending another session

`.claude/skills/close-session/SKILL.md`, under "How a session ends", holds how one session ends another.

### A change reaching a group of my flows goes to its advisor alone

`knowledge/0010-playbook/0018-advising/advising-protocols/protocol-starting-a-group-of-flows.md` Step 9 holds the rule.

## Step 3 — Ground it

Read every file the message names. Never state a fact from memory.

## Step 4 — Type it in

```
.claude/tools/panes.py say --to NN --line "<the paragraph>"
```

It types the paragraph and presses return. It sends.

It prints the pane id: typed. A note opening "Typed" names a busy reader: typed too, never again. Nothing printed → `.claude/skills/session-control/SKILL.md` Step 2 holds what follows.

## Step 5 — Report

Read the target's transcript. Its record names the file.

The paragraph shows there once → it landed.

Not there, and the target is working → say it is queued, unproven.

Say which session it reached, and quote nothing back.

Gone → say so, and hand me the paragraph instead: "Send to session NN.", above a copy block.

## Never

Never leave it unsent. I run this to send, not to draft.

A message I want to read first is a hand-off in chat: "Send to session NN.", above a copy block.

Never send to my own number.

Never claim it landed before the target's transcript shows it.
