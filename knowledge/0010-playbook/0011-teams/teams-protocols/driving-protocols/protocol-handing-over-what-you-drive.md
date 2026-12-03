# Protocol — Handing Over What You Drive

Up: [[driving-protocols-MOC|Driving Protocols]]

When a session you drive, or your own seat, passes System's handover threshold.

## A session you drive, in order

1. **Read each session you drive after each moment.** Its context against System's handover threshold, the same % its Handover page reads. Skill: `session-control`.
2. **Past the threshold, decide its finish first, as if no handover came.** Its work holds → save it, and close it in a full drive. No handover. Skill: `session-control`.
3. **Otherwise, hand it over and answer at once.** The handover runs in the background. Its account, model and effort: `.claude/lib/handover.py` decides them. Skill: `session-control`.
4. **Its successor reads the copies, then ends its turn.** Skill: `session-control`.
5. **Past the wrap-up threshold, a working session wraps up.** A hook tells it so, after each tool call. `.claude/rules/thinking.md` lists every stop, under "Finish what was asked". Its finish comes to you. Skill: none, the hook.
6. **A full window is a finish too.** Skill: `session-control`.
7. **A failed handover leaves it in its seat.** Skill: `session-control`.

## Your own seat, in order

1. **Read your own context after each moment.** The same % the Handover page reads. Skill: `session-control`.
2. **Past System's threshold, hand over between moments.** Never in the middle of a moment. Skill: `session-control`.
3. **Run `session-handover` yourself.** Its account, model and effort: `.claude/lib/handover.py` decides them. No page, and no press. Skill: `session-handover`.
4. **Your successor's first message ends with the drive your seat last took, in place of `/session-successor`.** Skill: `handover-resume`.
5. **Your successor drives on.** It takes the seat, reads every handover copy, then runs that drive line, as if I had asked for the drive. [[protocol-taking-the-drive|Taking The Drive]] then rules what it does first, and it arms the wait again. Skill: `0-session-start`, then `1-team`.
6. **A failed handover leaves you in the seat.** Skill: `session-control`.

## Held throughout

Whoever drives a session hands it over. A driver nobody drives hands itself over.

A session you drive gets no Handover page.

A session whose driver is capped waits for the driver's reset.

## What reaches me

Nothing. Only a failed handover, through [[protocol-stuck|Stuck]].
