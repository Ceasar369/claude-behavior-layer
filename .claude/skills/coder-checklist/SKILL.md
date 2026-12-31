---
name: coder-checklist
description: Builds one big agreed work alone, by one checklist, from its first line to its last.
allowed-tools: Read, Write, Edit, Glob, Grep, Skill
argument-hint: "[the agreed work] — omit for the work in hand"
---

# Coder Checklist

1. Read the agreed work whole: its rulings, then its finish lines.
2. Write objectives.md in your folder. One line is one result,
   with its check, and 40 files at most.
   What unlocks others comes first. Every finish line is covered.
   Nothing goes beyond the work.
3. Take the first open line. Build that one alone,
   by the coder `5-coder` picks for it.
4. Its check passes: mark it, and show what the check printed.
   Add one note for whoever builds the next line.
5. The list proves wrong: change it, and say why under the line.
   Never drop a line in silence.
   A behaviour no ruling settles: ask who launched you.
6. Nearly full: end the line in hand, then run session-handover.
   Your successor reads the list first, runs the last green
   line's check again, then goes on from step 3.
7. Every line green: run `6-verify` once,
   then each finish line again.
8. One fresh session, which built none of it, reads it all, once.
   Each fault it proves joins the list. Repair it, with its test.
   One older than the work goes as
   `knowledge/0010-playbook/0011-teams/the-mission-rules.md` rules.
9. That same session reads the repairs alone, once.
   Repair what it proves there, each with its test.
10. Nobody reads again. Hunt nothing beyond the work. Report.

## The list

It takes the shape `python3 .claude/tools/mission-close.py --help` reads:

```
- [x] A deleted draft waits for its undo.
  Run: `<its test file>` → 0 fail
  Shown: 14 pass, 0 fail
  Next: the draft's date is read in one place

- [ ] A closed list refuses a new draft.
  Run: `<its test file>` → 0 fail
```

The finish lines stand first, their words never changed. Your own lines go under them. Step 3 takes the first open line of yours: a finish line turns green at step 7.

Each `Run:` is a whole command that only reads or tests, run again as the work closes.

A list that already stands is gone on with, by step 6, never written again.

Report means `mission-close.py`, as its help says.

## In a team

Your list is your mission's objectives file, never a second one.

Your lead hands your seat over: end your line, then your turn.

Steps 8 and 9 are your stage's tester's. After step 7, wait for it, as `knowledge/0010-playbook/0011-teams/the-mission-rules.md` rules under "Your tester". No tester → launch the fresh session yourself, through `session-launch`.
