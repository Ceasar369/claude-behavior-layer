# Protocol — Sizing A Stage

Up: [[teams-protocols-MOC|Protocols]]

When you place a plan's missions into stages, by what each needs.

## The steps, in order

Every step's skill is `team-stages`.

1. **Put each mission needing nothing in stage A, up to `.claude/lib/needs.py`'s cap.** One past it takes the next letter with room, and still launches at once. A later mission launches once each mission it needs has stopped, checked by its lead.
2. **Hold back a mission calling a part still being built.** It needs the mission building that part, with the result it uses. It runs beside it only when it finishes without it, on fixtures. A mission whose last check needs that part's output needs it too. A mission passes on the test files it changed. A whole run never holds it back.
3. **Split two missions that meet.** Two missions writing one part are read file by file. Meeting at any step, the one that waits needs the other, with the file both write. Two missions each adding their own lines to one list do not meet. Neither needs the other.
4. **Write my word as a need.** `team-stages` Step 7 rules it. My "hold" is no need: [[protocol-pause-and-resume|Pause And Resume]].
5. **Place each later mission one stage past the latest mission it needs.** That stage full, it takes the next letter with room. Only steps 2, 3 and 4 hold it back. `needs.py check` refuses a later mission naming none while an earlier letter has room: it moves up. A mission joining mid-drive too: its lead places it, whoever adds it.

## What reaches me

The plan, one line per stage, in chat and on your page. Under it, one line per pair kept apart, as its need: the mission that waits, the mission it needs, and the file both write, the result it uses, or my word.
