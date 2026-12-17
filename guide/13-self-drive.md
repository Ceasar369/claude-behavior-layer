# 13 — Drive yourself

One task taken to its end, checked, then the session stops itself.

## What it does

`/team-drive itself` takes the task you hand it to its end, verified and visible. It makes each choice as you would. Then it writes a short report, and stops its own session. One task alone needs no team: this is it.

## Your first try

In session 04, from 12:

```
/team-drive itself: write code/guide-lines.txt, holding exactly what python3 code/guide-lines.py prints, then check it matches a fresh run.
```

In my walk of the skill this one replaced: two minutes and thirty-five seconds. It wrote the file, and checked it against a fresh run with `cmp`, byte for byte. It ran its own code check. Then it stopped its session, and the pane closed.

It ends on a short report: what changed, what it checked.

## Unproven here

- A task longer than a few minutes.
- `/team-drive itself`, by that name. My walk ran the skill it replaced.
- A drive of itself in a fresh session. Mine ran in a session that had already worked.

## Check

```
python3 code/guide-lines.py > /tmp/fresh.txt
cmp /tmp/fresh.txt code/guide-lines.txt
```

`cmp` prints nothing when the two match. 04's pane is gone.
