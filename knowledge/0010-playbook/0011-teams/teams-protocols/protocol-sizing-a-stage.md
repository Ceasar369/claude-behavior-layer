# Protocol — Sizing A Stage

Up: [[teams-protocols-MOC|Protocols]]

When you place a plan's missions into stages, by what each needs.

## The steps, in order

Every step's skill is `team-stages`.

1. **Put each mission needing nothing in stage A.** A later mission launches once each mission it needs has stopped, checked by its lead. A plan holding no number stops a stage at `.claude/lib/needs.py`'s cap: one past it takes the next letter with room, and still launches at once.
2. **Hold back a mission calling a part still being built.** It needs the mission building that part, with the result it uses. It runs beside it only when it finishes without it, on fixtures. A mission whose last check needs that part's output needs it too. A mission passes on the test files it changed. A whole run never holds it back.
3. **Sort two missions writing one file.** Read the file, and both missions' rules. The later uses what the earlier writes → it needs it, with that use, a call or a test. Both rewrite one function → the one that waits needs the other, with the file and that function. Each writes its own lines → neither needs the other: write their seam, as `team-stages` Step 5 says.
4. **Write my word as a need.** `team-stages` Step 7 rules it. My "hold" is no need: [[protocol-pause-and-resume|Pause And Resume]].
5. **Place each later mission one stage past the latest mission it needs.** Only steps 2, 3 and 4 hold it back. `needs.py check` refuses a later mission naming none: it moves up. A mission joining mid-drive too: its lead places it, whoever adds it. In a plan holding no number, a full stage sends it to the next letter with room.
6. **Fold checks that wait alike, by threes.** `python3 .claude/tools/needs.py folds NN` prints each fold: check missions naming the same missions, and waited on by the same ones. One mission takes each fold, a step per flow. A builder never folds with its own check. Work whose needs differ never folds. A flow whose check reads red leaves its fold, as a mission of its own. Two small missions in line merge too, as `team-stages` Step 6 says.
7. **Read the longest chain, in minutes.** `python3 .claude/tools/needs.py chain NN` prints it. A cut that shortens it wins: cut again while one does.

## What reaches me

The plan, one line per stage, in chat and on your page. Under it, one line per pair kept apart, as its need: the mission that waits, the mission it needs, and the result it uses, the function both rewrite, or my word. Then its longest chain, in minutes.
