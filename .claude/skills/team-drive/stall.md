# The stall alarm rings

`team-drive` Step 5 reads this table.

| Case | What you do |
|---|---|
| Waiting on each other | Do what the session waiting on you waits on. |
| Frozen mid-turn | Read its transcript. A hang: type "Go on with your mission." once. |
| Whole drive idle | Give each idle session its next work, or its stop. |
| Run overdue | Read the run's log, and say what holds it. |
| Question unread | Answer it, by Step 3. |
| Test run too slow | Say go on, or cut it to the files changed. |
| Session forgotten | Send it its next work now, or its stop. |
| No objective finished | A first ring: Unblock it, below. A ring in a row: Two in a row, below. |
| An hour in | Count what is left against its objectives. One left, or none → let it end. More → share its unmarked work out now, its failing test files first, as missions of their own, side by side, no file in two. One piece, not to be split → hand it over, by Step 6. |

## Unblock it

Read the session's last turns, its run's log, and its first unmarked objective. Type it what blocks, and the way around: a smaller cut, a ruling, a file freed, a test dropped. An objective past double its minutes is cut or rewritten. A bare "go on" answers nothing. Say the block you named under Done, in one line: the next ring compares with it.

## Two in a row

The block you named last is gone, and another holds → name the new one, as a first ring.

The same block holds → its seat goes to a fresh session:

1. Type it: "Write `stuck.md` in your folder: what blocks, what you tried, what failed, and how things run: each server's and each walk's start command, word for word. Start no new run. Then stay idle."
2. Its turn ended → `python3 .claude/tools/successor.py hand SS --by NN --stuck`, in the background.
3. It ends with "successfully" → type the successor: "Go on at your first unmarked objective." Add each ruling its mission file lacks.

Its mission holds two pieces of work → split it instead, by `finishes.md`.
