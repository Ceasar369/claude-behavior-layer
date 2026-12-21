# 09 — Agenda

Your agenda: what you want worked on, under topics, and what waits on what.

## What it does

`/agenda` keeps the items you dictate, each under a topic. 1100 draws them, under Agenda. Agenda sits under the utilities button on its rail, closed until you open it. Your agenda lives on your Mac, in `.claude/state/agenda/`. Each `/8-ship` copies it into `agenda-copy/agenda/`. Git keeps that copy once you type `! git add agenda-copy`, then `/8-ship` again: 06.

## Your first try

In session 02:

```
/agenda add three items under Behaviour, each medium. One: the README names the line a newcomer types first. Two: code/guide-lines.py gets a test. Three: this trial folder is deleted once the walk ends, after the other two.
```

The agenda starts on its first command: `.claude/state/agenda/README.md` appears. A small item, one session under an hour, is refused: a session does it at once. I have not walked this line since that rule. My earlier walk took one minute.

It may propose one line more. Mine proposed a "Mine" line for item 3: an item only I can act on. I said yes.

Open `http://localhost:1100/agenda`. It draws the three under Behaviour, the first two arrowing into the third.

## Your own topics

Until you name your topics, one stands in: Behaviour. Document 20 names yours.

## Unproven here

- `/agenda` by its new name. My walk ran its older name.
- Your own topics. My walk kept Behaviour.

## Check

- `.claude/state/agenda/` holds `README.md`, and one file per item.
- 1100's Agenda page shows the three items under Behaviour.
