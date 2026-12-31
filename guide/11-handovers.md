# 11 — Handovers

A session's conversation saved, resumed in a fresh session, then reported.

## What they do

A session's context fills as it works. A handover gives its seat to a fresh session, which reads what the first saved, and goes on.

- `/session-handover`, from 06, does it at once, in one line.
- `/session-resume NN`, typed in any other session, does it in one step. Its hook saves NN's conversation first, then hands the seat over.
- `/session-report` writes where the work stands into one file, for another session to read.

## A second session, waiting

Type into 02:

```
/session-launch one session: it waits for my next message.
```

Session 03 opens below 02, and waits.

## Resume

In 03:

```
/session-resume 02
```

A hook saves 02's conversation as `handovers/1.md`, turn by turn. Then it answers:

```
Session 02's successor successfully launched, from handovers/1.md. It takes seat 02 now, and 02's pane closes.
```

The successor opens under another number for about fifteen seconds, then takes 02. It reads the copy, takes its role again, reads where the work stands, then lays out the next steps. A session building by a checklist lays out nothing: its successor reads the list, and goes on at once from its next open line. In my walk: twenty-two seconds to the seat, almost seven minutes to its first turn. The old pane closes.

## Report

In 02, now the successor:

```
/session-report
```

It writes `.claude/state/sessions/02/report.md`: Agreed, Done, Next and Open. Each ruling quotes your words, and each check its proof. It also says Agreed, Next and Open in chat, then waits. In my walk: four minutes.

## Unproven here

- `/session-resume` in one step, its hook saving first. My walk ran the older two steps.
- The report laid out in chat. My walk preceded that change.

## Check

- `.claude/state/sessions/02/handovers/1.md` exists.
- The successor's status line shows `02`.
- `.claude/state/sessions/02/report.md` exists.

Session 03 still waits. Document 12 uses it.
