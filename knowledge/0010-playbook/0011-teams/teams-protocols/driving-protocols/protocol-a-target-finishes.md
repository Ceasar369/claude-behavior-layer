# Protocol — A Target Finishes

Up: [[driving-protocols-MOC|Driving Protocols]]

When a target you drive answers, stops working, or ends on any state.
Run by: `team-drive`.

## The steps, in order

1. **Read its state.** Skill: `team-drive`.
2. **Check it.** A fault older than its mission, named in its findings, launches its own mission at once. Anything else it leaves that blocks nothing waits for its stage's close. Skill: `team-check`, then `team-drive`.
3. **Give it its next work, or its stop.** Nothing sits idle on work you hold. Work waiting on another target goes as [[the-stages|The Stages]] rules, under "Every plan runs by need". Skill: `team-drive`.
4. **Keep its work, then stop it.** Who stops it: [[the-teams-axioms|The Teams Axioms]], axiom 3. Skill: `9-stop`.
5. **Capped: wait for its reset.** When the capped account is your own, "Resume the drive." is typed into you at the reset. A drive I paused stays paused. Skill: `team-drive`.
6. **Error: retry, as `.claude/moments/thinking.md` rules under "Finish what was asked",** each try after a pause. Skill: `team-drive`.
7. **Blocked: type nothing into it.** A dialog holds it, and a Return there picks option 1. Only my hand answers it. Skill: `team-drive`.
8. **Gone: keep its work, then bring it to me.** Skill: `team-drive`.
9. **Past its threshold: hand it over, and answer at once.** [[protocol-handing-over-what-you-drive|Handing Over What You Drive]]. Skill: `team-drive`.
10. **Move on.** A mission is ready → [[protocol-a-mission-goes-out|A Mission Goes Out]], step 3. Every session of a stage stopped → [[protocol-closing-a-stage|Closing A Stage]]. Every target ended → [[protocol-ending-the-drive|Ending The Drive]]. Otherwise, end your turn: your wait arms itself. Skill: `team-drive`.

## Held throughout

| Case | It keeps through |
|---|---|
| A checked mission | `9-stop` |
| A driver's session | `9-stop` |
| A gone session | `drive.py keep` |

A lead never runs `drive.py keep` before `9-stop`.

## What reaches me

A blocked or gone target, an error three times in a row, and steps a finished target leaves my hands. Every other target goes on, as `.claude/moments/thinking.md` rules under "A neighbour is not a block".
