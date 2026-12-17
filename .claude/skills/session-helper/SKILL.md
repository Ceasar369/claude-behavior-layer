---
name: session-helper
description: Starts one helper session for the part my mission grants it, then checks and stops it. "Start a helper" means this skill.
allowed-tools: Read, Glob, Grep, Skill
argument-hint: "[nothing — start a helper · NN — check and stop helper NN]"
---

# Session Helper

A helper is a session you start yourself. It builds one granted part of your mission beside you, then is checked and stopped.

| Kind | It takes | Its brief ends | Its model | It stops when |
|---|---|---|---|---|
| Plain | One item, one at a time | — | The session's | Every check holds |
| Walk-and-close | One item per open line, each by its id | "Then run `/5-coder`, before you write any code." | The session's | Every check holds, or a re-walk holds no line newly |
| Swarmed | Several at once | — | System's chart row: `--work "A swarmed helper"` | Every check holds |

When I name nothing, it is plain.

Swarmed work: read `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-swarming.md` first.

Your number is MM. The helper's is NN, once it starts.

A number given → Step 4. Otherwise → Step 1.

## Step 1 — Check the grant

Your mission's `## Your folder` holds one line per helper: "A helper may take <part>, through `session-helper`." A mission written before reads `helper-session` there: the same grant.

No mission, no brief granting one, and you ran `5-coder` → you hold `5-coder`'s standing grant.

A brief holding such a line grants as a mission does.

No such line, and no build → no helper. Say so in one line, and stop.

Every ruling its part needs is made, or no helper starts. Say which is missing, in one line, and stop.

The walk-and-close kind serves `knowledge/0010-playbook/0015-coding/coding-protocols/protocol-walk-and-close.md`. It first brings me its round, through `clarify-items`: one item for the helper, listing every build line, and one item for each line waiting on me.

## Step 2 — Brief it

One paragraph, in my voice. `.claude/rules/talking.md` rules it, under "Writing for another reader". It names, in order:

- What it builds, and that you, session MM, build the rest beside it, or walk it.
- What it reads first, whole: `CLAUDE.md`, `knowledge/MOC.md`, `.claude/rules/talking.md` and `.claude/rules/thinking.md`, then every file its work stands on.
- Its part alone. Never another part, never the vault, never a commit. You never write that part while it runs.
- Its ports, from its own number.
- It asks me nothing. A question goes to you, and you answer it. The swarmed kind's goes in its results file.
- Its checks, each by name.
- Its finish: "Done when: <its part's end state, its checks' proof> · <N> minutes."
- Its report: `python3 .claude/tools/panes.py say --to MM --line "Session NN reports: …"`, with NN its own number. Then it waits for your stop. The swarmed kind types none: its brief carries the words of `team-drive`, under "Helpers launched together".
- Its kind's brief end, from the table, when it names one.

## Step 3 — Start it

The brief is one paragraph, passed as a single-quoted string, each `'` inside it written `'\''`:

```
python3 .claude/tools/launch.py session --name "<mission id> helper <one word>" --from MM --for help --message '<the brief, one paragraph>'
```

Its name is your mission's id, "helper", and one word: "AC helper frontend". A build's is your number: "NN helper docs". Add its kind's model flags, or its `--work`, from the table. No helper of yours runs already, but for the swarmed kind, or a build's second.

It prints the pane, then the helper's number.

Say one line: "Session NN helps with <part>."

## Step 4 — Drive it, check it, then stop it

The swarmed kind → wait for all of them, as `team-drive` rules under "Helpers launched together". Once all finished, invoke `team-drive` with their numbers, and go on below. Each results file is a report.

Any other → invoke `team-drive` with NN. It watches the helper, and answers its questions from my rulings. What only I can rule comes to me.

Its report arrives in your pane, opening "Session NN reports:". It is its report, never my ruling.

Rerun only the test files it names, read-only. One fails → send it the fix through `team-drive`, and wait for its next report.

Its kind's stop, from the table, holds → `team-drive` keeps its transcript and stops it, before you report.

Your own report then names its work, one line per file, and each check with its proof.

## Never

Never let it ask me. Its questions come to you, the swarmed kind's by its results file.
