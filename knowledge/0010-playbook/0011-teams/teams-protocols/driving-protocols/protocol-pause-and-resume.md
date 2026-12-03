# Protocol — Pause And Resume

Up: [[driving-protocols-MOC|Driving Protocols]]

When I pause your drive, when it reaches a pause point, or when I resume it.

## The steps, in order

1. **"Hold" and "Pause the drive." pause it the same way.** I type either, or pause it on the whole plan. Both end the step in hand, then stop the wait: nothing launches, not even a new mission, and nothing stops, until I say "Resume the drive." Skills: `1-team` and `team-drive`.
   - A pause point I named in the plan pauses it too, once the drive reaches it: after a stage, after a mission, or before a team launches. End the step you are on, then tell me in one turn what finished, and where to look. A pause after a stage holds every later stage until I resume, even one ready by its needs. Skill: `team-drive`.
2. **Hold still while paused.** Skill: `team-drive`.
3. **Stay my team lead.** My words reach you at once, and you answer as always. Skill: `1-team`.
4. **"Resume the drive." resumes it, and arms the wait.** I type it, or resume it on the whole plan. Read each session's need, handle every finish that came while paused, then arm your wait again. Skills: `1-team` and `team-drive`.
5. **Let what waited go.** Each mission now ready goes out: [[protocol-a-mission-goes-out|A Mission Goes Out]], step 3. A stage that ended while paused closes now: [[protocol-closing-a-stage|Closing A Stage]]. Skill: `1-team`.

## Held throughout

| Case | Command |
|---|---|
| My "hold" or "Pause the drive." | `drive.py pause`, then the wait stops |
| A pause point after a stage | `drive.py point` |
| Before a team launches | `teams.py pause` |
| "Resume the drive." | `drive.py resume` |

## What reaches me

Nothing. While paused, the whole plan shows the drive paused.
