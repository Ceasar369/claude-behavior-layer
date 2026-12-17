# 14 — Teams

A team of its own: a team lead, one mission, and a helper.

## What it does

`/session-new` starts a new team on your subject, led by its own team lead, when you say "Start a team". The team lead plans with you, writes each mission, and launches it. A mission holds one grant line per helper, each for one part, through `/session-helper`. Swarmed work starts several helper sessions at once: `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-swarming.md` says how.

Here the team runs without a drive: you carry each step by hand. Document 17 drives one.

## Start the team

In 02:

```
/session-new start a team: a word count for the guide: code/guide-words.py prints each guide document's word count, then the total, with a test beside it.
```

Team 10 opens below. A team takes the lowest free ten, with no word to name another.

Its first plan, from a bare subject, held far more than I asked: discovery, a prototype, and two more stages. It took eight minutes.

## Every ruling, in one line

So your line to a team lead carries every ruling: what each mission does, who it is for, when, why, and what it may not do. Type into 10:

```
No. Plan one stage, A, of one mission alone, A1 word counter: it writes code/guide-words.py, which prints each guide document's name and word count, then the total, a word being what wc -w counts; and code/test_guide_words.py beside it, which checks every count against wc -w. Its mission's Your folder holds this line: A helper may take the test, code/test_guide_words.py, through session-helper. A1 builds the script, and starts that helper for the test. My rulings, up front: who, me; when, now; why, to try a team of one. The output is plain text, a name then its count, as code/guide-lines.py prints. No discovery, no prototype, no later stage. No commit, no push, no server, no band 00. Once I agree, launch A1 without a drive.
```

It planned A1 alone. Its plan shows at `http://localhost:1100/p/plan/10`.

A helper needs its grant in the mission: "A helper may take <part>, through `session-helper`." `/session-helper` runs only inside a mission that holds it. The team lead writes the line when your words ask for it, as mine did.

## Launch the mission

Type into 10:

```
Agree. Launch A1 now, without a drive.
```

10 writes A1's mission, and readies its row. Its move asks you to press Launch on 1100. A1 opens as session 11.

A line typed while 10 works waits in line until its tool call ends. Never type it twice.

## The helper

11 builds the script, then starts a helper, 12, for the test. My last walk's 11 asked nothing first: "Your mission says "start one helper", so I didn't ask you first." If yours lays out one item first, a helper writing the test, type into 11:

```
Agree item 1.
```

12 writes the test, and reports to 11. 11 checks it, then stops 12.

11 then writes its report. Its move tells you to tell session 10 that A1 is complete.

## Close it

Type into 10:

```
A1 is complete. Its report: .claude/state/sessions/11/report.md.
```

10 reruns each test file 11's report names that no green run of 11's proves, never a browser walk, and keeps its verdict. It holds: 10 keeps 11's work, then stops 11 itself.

That ends the plan. Then type `/9-stop` into 10.

End to end, my team took 37 minutes.

## Unproven here

- `/session-new` and `/session-helper` by their new names. My walk ran their older names.
- A drive in this team. I left it out.
- A mission with no grant line, asking for a helper.
- Pressing Launch for A1, and 10 stopping 11 itself. My walk ran neither.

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
