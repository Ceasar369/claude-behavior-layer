# 14 — Teams

A team of its own: a team lead, and one mission.

## What it does

`/session-new` starts a new team on your subject, led by its own team lead, when you say "Start a team". The team lead plans with you, has each mission written, and launches it. A mission may start a helper for one part of its work, through `/session-helper`, with no word of yours. A helper takes only a part that touches nothing of the mission's: no file of both, no result either needs. Swarmed work starts several helper sessions at once: `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-swarming.md` says how.

A plan you agree starts by itself. Your team lead then drives it: it launches each mission, answers it, and reads what it leaves. Document 17 drives one while you sleep.

## Start the team

In 02:

```
/session-new start a team: a word count for the guide: code/guide-words.py prints each guide document's word count, then the total, with a test beside it.
```

Team 10 opens below. A team takes the lowest free ten, with no word to name another. It says your words back, and 02 confirms them by itself.

Its first plan, from a bare subject, held far more than I asked: discovery, a prototype, and two more stages. It took eight minutes.

## Every ruling, in one line

So your line to a team lead carries every ruling: what each mission does, who it is for, when, why, and what it may not do. Type into 10:

```
No. Plan one stage of one mission alone, AA word counter: it writes code/guide-words.py, which prints each guide document's name and word count, then the total, a word being what wc -w counts; and code/test_guide_words.py beside it, which checks every count against wc -w. AA builds the script, then its test, with no helper. My rulings, up front: who, me; when, now; why, to try a team of one. The output is plain text, a name then its count, as code/guide-lines.py prints. No discovery, no prototype, no tester mission, no later stage. No push, no server, no band 00.
```

It plans AA alone. Its plan shows at `http://localhost:1100/p/plan/10`.

A mission wears two letters for life, the first its stage's. Its session's number is another thing.

## Agree the plan

Type into 10:

```
Agree. Start now.
```

10 launches a writer session, which writes AA's mission. Then 10 launches AA itself, as session 11, with no press of yours.

A line typed while 10 works waits in line until its tool call ends. Never type it twice.

## No helper here

11 builds the script, then its test, and runs it. It asks you nothing.

No helper starts: the test needs the script, so both stay 11's. A part that touched neither could go to a helper, which builds it, files its report with 11, then stops itself.

## How it closes

You type nothing. 11 runs the proof of each of its objectives. All hold → it files its report with 10, in `.claude/state/sessions/10/reports/AA/`, and stops itself. One does not → it stays, and 10 answers it.

10 reads the report, then ends the plan. Then type `/9-stop` into 10.

End to end, my team took 37 minutes, with each step carried by hand.

## Unproven here

- `/session-new` and `/session-helper` by their new names. My walk ran their older names.
- This team as it runs now: the plan starting by itself, its writer session, and 11 building both files, then stopping itself. My walk gave the test to a helper, and carried each step by hand.

## Check

```
python3 code/guide-words.py
wc -w guide/*.md
```

Both print the same count for each document, and the same total.

```
taskpolicy -b python3 code/test_guide_words.py
```

The test passes. `taskpolicy -b` runs it at low priority.
