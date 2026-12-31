# The stall alarm rings

`team-drive` Step 5 reads this table.

| Case | What you do |
|---|---|
| Session silent | It asks → answer it, by Step 3. Nothing settles it → place your verdict, and tell me, naming the session. It waits on you → do that. Otherwise send it its next work now, or its stop. |
| Frozen mid-turn | A hang: type "Go on with your mission." once. |
| Run overdue | Read the run's log, and say what holds it. |
| Test run too slow | Say go on, or cut it to the files changed. |
| Server too busy | Find what keeps it busy, and have a session mend it. Nothing stopped it. |
| No objective finished | A first ring: Unblock it, below. A ring in a row: Two in a row, below. |
| An hour in | A first ring: An hour in, below. Any later one: Its second ring, below. |

## Unblock it

Type it what blocks, and the way around: a smaller cut, a ruling, a file freed, a test dropped. An objective past double its minutes is cut or rewritten, but a checklist's: its session cuts its own lines smaller, and nobody rewrites mine. Say the block you named under Done, in one line: the next ring compares with it.

## An hour in

Name what holds it, then do its act:

| What holds it | Your act |
|---|---|
| It waits for a test turn | Cut its run to the files changed. |
| It waits on another session | Move that session first. |
| It reads its mends again | One last reading, then it ends. |
| It simply builds | It goes on. Its work is never shared out. |
| It only reads, searches or tests, two pieces left | Split it, as Two in a row says. |

In every case, get one finish time from it, for everything.

An older fault holds it → it ends, as `the-mission-rules.md` rules under "A fault older than your mission". Launch that fault's own mission at once.

## Its second ring

It comes 30 minutes after the first, then each 30 more, to the lead and the seat driving it. The seat above picks one end, and types it to the lead:

- It goes on, with a new finish time.
- It ends on what is proven. Its open lines become a later mission, through `team-stages`.

Nobody drives the lead → the lead picks, and tells me in one line.

## Two in a row

The block you named last is gone, and another holds → name the new one, as a first ring.

The same block holds → its seat goes to a fresh session:

1. Type it: "Write `stuck.md` in your folder: what blocks, what you tried, what failed, and how things run: each server's and each walk's start command, word for word. Start no new run. Then stay idle."
2. Its turn ended → `python3 .claude/tools/successor.py hand SS --by NN --stuck`, in the background.
3. It ends with "successfully" → type the successor: "Go on at your first unmarked objective.", or "Go on by your checklist, from its next open line." to one building by it. Add each ruling its mission file lacks.

A mission that only reads, searches or tests, holding two pieces → share its unmarked work out instead, as missions of their own, side by side, no file in two. One that builds is never split: its blocked line is cut smaller in its own list.
