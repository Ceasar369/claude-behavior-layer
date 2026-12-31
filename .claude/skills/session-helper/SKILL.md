---
name: session-helper
description: Starts one helper session for a part of my work, then reads its report once it stops itself. "Start a helper" means this skill.
allowed-tools: Read, Glob, Grep, Skill
argument-hint: "[nothing — start a helper · NN — check and stop helper NN]"
---

# Session Helper

A helper is a session you start yourself. It builds one part of your work beside you, then stops itself once its finish is proven.

| Kind | It takes | Its model |
|---|---|---|
| Plain | One item, one at a time | The session's |
| Swarmed | Several at once | System's chart row: `--work "A swarmed helper"` |

When I name nothing, it is plain.

Swarmed work: read `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-swarming.md` first.

Your number is MM. The helper's is NN, once it starts.

A number given → Step 4. Otherwise → Step 1.

## Step 1 — Check its rulings

Every ruling its part needs is made, or no helper starts. Say which is missing, in one line, and stop.

Its part touches yours, one file of both or a result either needs → no helper starts: the part stays yours.

## Step 2 — Brief it

One paragraph, in my voice. `.claude/moments/writing.md` rules it, under "Writing for another reader". It names, in order:

- What it builds, and that you, session MM, build the rest beside it.
- Its part alone. Never another part, never the vault, never a commit. You never write that part while it runs.
- Its ports, from its own number.
- It asks me nothing. A question goes to you, and you answer it. The swarmed kind's goes in its results file.
- Its checks, each by name.
- Its finish: "Done when: <its part's end state, its checks' proof> · <N> minutes."
- Its stop: `session-launch`'s closing words for a helper, under "Every message". The swarmed kind's brief carries `team-drive`'s instead, under "Helpers launched together".
- For a part that is code, at its end: "Then run `/5-coder`, before you write any code."

## Step 3 — Start it

The brief is one paragraph, passed as a single-quoted string, each `'` inside it written `'\''`:

```
python3 .claude/tools/launch.py session --name "<mission id> helper <one word>" --from MM --for help --message '<the brief, one paragraph>'
```

Its name is your mission's id, "helper", and one word: "AC helper frontend". A build's is your number: "NN helper docs". Add its kind's model flags, or its `--work`, from the table.

It prints the pane, then the helper's number.

Say one line: "Session NN helps with <part>."

## Step 4 — Drive it, then read its report

The swarmed kind → wait for all of them, as `team-drive` rules under "Helpers launched together". Once all finished, invoke `team-drive` with their numbers, and go on below. Each results file is a report.

Any other → invoke `team-drive` with NN. It watches the helper, and answers its questions from my rulings. What only I can rule comes to me.

Its finish proven, it files its report in your folder, then stops itself. Its stop wakes you, and the wake names that report. It is its report, never my ruling.

Read it whole. Its "Each line" proves all its "Asked" sets → its tests are not run again. It leaves a part unproven → that part is yours to finish, or a new helper's.

Its Wait names you → answer what blocks it, through `team-drive`. It never stops itself red.

The swarmed kind, and one a number names that still runs → rerun only the test files it names, read-only. One fails → send it the fix through `team-drive`. Every check holds → `team-drive` keeps its transcript and stops it, before you report.

Your own report then names its work, one line per file, and each check with its proof.

## Never

Never let it ask me. Its questions come to you, the swarmed kind's by its results file.
