# Protocol — Handing Over What You Drive

Up: [[driving-protocols-MOC|Driving Protocols]]

When a session you drive, or your own seat, passes its handover threshold, as [[the-drives|The Drives]] sets it under "Two words".
Run by: `team-drive`.

## A session you drive, in order

1. **Read each session you drive after each moment.** Its context against its handover threshold, the same % its Handover page reads. Skill: `team-drive`.
2. **Past the threshold, decide its finish first, as if no handover came.** Its work holds → save it, and close it in a full drive. No handover. Skill: `team-drive`.
3. **Otherwise, hand it over and answer at once.** The handover runs in the background. Its account, model and effort: `.claude/lib/handover.py` decides them. Skill: `team-drive`.
4. **It writes its report first. Its successor reads that report and the last conversation alone, then ends its turn.** One building by a checklist goes on by itself, from its next open line. Skill: `team-drive`.
5. **Past that threshold, a working session wraps up.** A hook tells it so, after each tool call. `.claude/moments/thinking.md` lists every stop, under "Finish what was asked". Its finish comes to you. Skill: none, the hook.
6. **A full window is a finish too.** Skill: `team-drive`.
7. **A failed handover leaves it in its seat.** Skill: `team-drive`.

## Your own seat, in order

1. **Read your own context after each moment.** The same % the Handover page reads. Skill: `team-drive`.
2. **Past your threshold, hand over between moments,** as `.claude/moments/thinking.md` rules under "Finish what was asked". Skill: `team-drive`.
3. **Run `session-handover` yourself.** No page, and no press. Skill: `session-handover`.
4. **Your successor's first message ends with the drive your seat last took, in place of `/session-resume`.** Skill: `session-resume`.
5. **Your successor drives on.** It takes the seat, reads your report and the last conversation, then runs that drive line, as if I had asked for the drive. [[protocol-taking-the-drive|Taking The Drive]] then rules what it does first, and it arms the wait again. Skill: `0-session`, then `team-drive`.
6. **A failed handover leaves you in the seat.** Skill: `team-drive`.

## Held throughout

Whoever drives a session hands it over. A seat nobody drives hands itself over.

A session you drive gets no Handover page.

A session whose driver is capped waits for the driver's reset.

## What reaches me

Nothing. Only a failed handover, through [[protocol-a-target-asks|A Target Asks]].
