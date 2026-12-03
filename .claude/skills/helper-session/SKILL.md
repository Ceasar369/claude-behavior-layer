---
name: helper-session
description: Starts one helper session for the part my mission grants it, then checks and stops it. "Start a helper" means this skill.
allowed-tools: Read, Glob, Grep, Skill
argument-hint: "[nothing — propose a helper · NN — check and stop helper NN]"
---

# Helper Session

A helper is a session you start yourself. It builds one granted part of your mission beside you, then is checked and stopped.

| Kind | It takes | Its brief ends | Its model | It stops when |
|---|---|---|---|---|
| Plain | One item, one at a time | — | The session's | Every check holds |
| Walk-and-close | One item per open line, each by its id | "Then run `/5-coder`, before you write any code." | The session's | Every check holds, or a re-walk holds no line newly |
| Swarmed | Several at once | — | Haiku, high: `--model haiku --effort high` | Every check holds |

When I name nothing, it is plain.

Swarmed work: read `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-swarming.md` first.

Your number is MM. The helper's is NN, once it starts.

A number given → Step 6. Otherwise → Step 1.

## Step 1 — Check the grant

Your mission's `## Your folder` holds one line per helper: "A helper may take <part>, through `helper-session`."

No such line → no helper. Say so in one line, and stop.

## Step 2 — Check the conditions

Every one holds, or no helper starts. Name the one that fails, and stop.

| Condition | Holds when |
|---|---|
| Granted | Step 1 found the line. |
| Ruled | I agree to this helper, as one item. Step 3 asks. |
| Its own part | It writes only that part, and you never write it while it runs. |
| Asks nothing | Every ruling it needs is made. It never asks me anything. |
| Named | Every message it sends opens "Session NN reports:". The swarmed kind sends none. |
| Checked, stopped | You rerun its named test files, then stop it, before you report. |
| On the plan | Its name is your mission's id, "helper", and one word: "C1 helper frontend". |
| One at a time | No helper of yours is running, but for the swarmed kind. |

## Step 3 — Propose it

Invoke `clarify-items` with one item: the part, what the helper builds, and its checks. Its `--then` is `/helper-session`.

The walk-and-close kind's round adds one item for each line waiting on me, as `knowledge/0010-playbook/0015-coding/coding-protocols/protocol-walk-and-close.md` step 3 rules.

Send brings you back here. Fold my answer through `clarify-items`.

Agreed → Step 4. Feedback → rework it through `clarify-items`. No agree → no helper.

## Step 4 — Brief it

One paragraph, in my voice. `.claude/rules/talking.md` rules it, under "Writing for another reader". It names, in order:

- What it builds, and that you, session MM, build the rest beside it, or walk it.
- What it reads first, whole: `CLAUDE.md`, `knowledge/MOC.md`, `.claude/rules/talking.md` and `.claude/rules/thinking.md`, then every file its work stands on.
- Its part alone. Never another part, never the vault, never a commit.
- Its ports, from its own number.
- It asks me nothing. A question goes to you, and you answer it. The swarmed kind's goes in its results file.
- Its checks, each by name.
- Its report: `python3 .claude/tools/panes.py say --to MM --line "Session NN reports: …"`, with NN its own number. Then it waits for your stop. The swarmed kind types none: its brief carries the words of `session-control`, under "Helpers launched together".
- Its kind's brief end, from the table, when it names one.

## Step 5 — Start it

```
python3 .claude/tools/launch.py session --name "<mission id> helper <one word>" --from MM --message "$(cat <<'EOF'
<the brief, one paragraph>
EOF
)"
```

Add its kind's model flags, from the table.

It prints the pane, then the helper's number.

Say one line: "Session NN helps with <part>."

## Step 6 — Drive it, check it, then stop it

The swarmed kind → wait for all of them, as `session-control` rules under "Helpers launched together". Once all finished, invoke `session-control` with their numbers, and go on below. Each results file is a report.

Any other → invoke `session-control` with NN. It watches the helper, and answers its questions from my rulings. What only I can rule comes to me.

Its report arrives in your pane, opening "Session NN reports:". It is its report, never my ruling.

Rerun only the test files it names, read-only. Never a whole folder, never a browser walk. One fails → send it the fix through `session-control`, and wait for its next report.

Its kind's stop, from the table, holds → `session-control` keeps its transcript and stops it.

Your own report then names its work, one line per file, and each check with its proof.

## Never

Never run two helpers at once, but for the swarmed kind.

Never write its part while it runs.

Never let it ask me. Its questions come to you, the swarmed kind's by its results file.
