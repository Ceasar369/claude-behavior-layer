---
name: behaviour-update
description: Brings the public layer's newest version into this project, makes its examples this project's own, and checks it still runs. "Update the layer" means this skill.
allowed-tools: Read, Bash, Edit, Grep, Glob, Skill
argument-hint: "takes no words"
---

# Behaviour Update

NN is your own session number. None → run `0-session` first.

## Step 1 — Update

Run `python3 .claude/tools/layer.py update`.

It refuses → say its line, and stop.

## Step 2 — Rule each clash

It stops on clashes → the merge is left open. Each line names one file, and what clashes.

1. This project's own facts, a filled stand-in or an example alone clash → keep them, inside the layer's newest rule. Ask me nothing.
2. Any other → run `clarify-items`, one item per file. Its `today` quotes this project's lines and the layer's. Its `decision` names the side to keep, or the lines joining both.
3. Settle each file as I rule, with Edit, then `git add` it.
4. Every file settled → run `python3 .claude/tools/layer.py finish`.

A file this project changed for itself alone moves to a new file of its own. New files never clash.

## Step 3 — Make its examples this project's

The layer's examples speak of rooms, drafts and lists. This project's sessions learn faster from their own work.

1. List what came in: `git diff HEAD~1 HEAD -- CLAUDE.md AGENTS.md .claude/moments .claude/rules .claude/skills knowledge/0010-playbook`. First time here → read those files and folders whole.
2. Read what this project is: its `CLAUDE.md`, its vault, its code.
3. An example that would not fit here → rewrite it on this project's own pages, files and words. One that fits any project stays.
4. A stand-in → fill it from this project's files. No file answers → name it in chat, for me.
5. Edit in your copy: `python3 .claude/tools/fix.py copy NN`, then `check NN`, then `land NN`. Then run `/8-ship`.

Change the example alone, never the rule it serves. Never touch a program or a test.

## Step 4 — Say what is new

Run `python3 .claude/tools/layer.py check`. Say each failed check's line, as the tool printed it.

A failed check is a failing step. Fix what this project holds, then run it again.

Then, in a few short lines:

- Each new skill, and when I would type it. Each renamed one, by both names.
- How many examples you rewrote, with one shown before and after.

The check's last line is mine: say it as my move.

## Never

Never change a shared file's rule to make a check pass. A fix to one goes through `behaviour-send`.
