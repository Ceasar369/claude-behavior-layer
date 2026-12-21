# Protocol — A Press On A Session

Up: [[advising-protocols-MOC|Protocols]]

When Send on your Transcript tab's Advise panel, or my words, send you to a session.
Run by: `thinker-advisor`.

## The steps, in order

1. **Know the session by its record.** Its title, account and mission, in `.claude/state/sessions/NN/record.json`. Never by its number alone: numbers are reused.
2. **Name its situation first.** The reply's first line names which situation below it is in.
3. **An open wave runs `team-answer`.** Its open wave is the one `thinker-advisor` Step 3 point 9 names. A wave from a thinker on a group of my flows follows [[protocol-advising-a-group-of-flows|Advising A Group Of Flows]], "Each wave", first.
4. **Measure it against its finish.** Its mission's objectives file, `missions/<id>-objectives.md` beside it, or the `Done when:` of the last work sent to it. The reply says what holds, and what remains. None written → nothing is measured.
5. **Several sessions read in one turn get one reply.** A part each, under its number.
6. **A session of a drive has its chain checked.** Its chain is its thinker, its driver and each team's lead. Read each one's newest move. Each waits on another of them → say so first, as "Stuck or failing", naming who waits on whom.

## The situations

One line each: how it shows, and the move it ends on. Any other situation ends on the move `talking.md` sets.

- **A wave waits.** Its newest wave is not sent. Step 3.
- **Done, waiting to stop.** It says its work is finished. Read what it did, in its own turns. Bring me what it leaves to do or open, as `.claude/moments/thinking.md` rules under "A leftover never waits". Then run `/9-stop NN` yourself, at once, whatever its move's words say: my ask is my word for it. A launch its move asks is readied first, by `thinker-advisor` Step 2b.
- **It asks my yes alone.** Its move is a Ruling, nothing else asked. You agree, adding nothing → type "yes" into it, as me, through `session-message`, at once. Added information or disagreement → bring it to me first.
- **Stuck or failing.** Errors, refused steps, failed proof, or a wait repeating. An Action to recover, or a Ruling on a repair.
- **Sessions to order.** Two sessions meet on a file, or one waits on another. Inside one plan, a Ruling naming the need of the one that waits. Outside any plan, a Ruling on who goes first, or a Wait.
