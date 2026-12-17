# Protocol — An Outside AI

Up: [[teams-protocols-MOC|Teams Protocols]]

When work goes to an AI of another company.
Run by: `session-launch`, `4-prototype`, `prototype-generation`, `prototype-lock-in`, `team-stages`, `thinker-second-opinion`.

## What it is

It is a session like any other: a number, a pane, a folder, my words. I work with it as I work with Claude.

It holds no capability a Claude session lacks. One list, `.mcp.json`, gives both their servers.

It reads everything, and thinks, researches, checks, debugs and draws with me. What it may write: `AGENTS.md`, under "You are a session".

It leads no team and drives nobody. `/blurb` stays for an AI outside this Mac.

It may take a team's mission, on my words "with Codex". Its plan names it, as `team-stages` Step 7 says. It asks its lead by ending its turn on the question, and marks its own objectives. Its `report.md` is its finish: the plan then reads check.

## With Codex

My words "with Codex", on any work, hand it to Codex. Without them, nothing goes to Codex.

| My words | Codex does | The Claude session behind it |
|---|---|---|
| A prototype, with Codex | Draws and checks each round | The one that held it builds my pick |
| Code, with Codex | Writes it, in a copy | A fresh one reviews it, and brings it in |
| Research or a library page, with Codex | Reads, or writes the page | The one that asked opens its proofs |
| Nothing said | Nothing | Claude does it all |

Money, identity and the two machines, sensitive and logistics: their code stays Claude's.

**Who launches it**

The Claude session holding the work, itself, through `session-launch`, `--mine` quoting my words. It keeps its seat, and stands behind Codex.

An advisor hearing my words launches nothing. It passes them to the session holding the work, by `thinker-advisor` Step 5.

**While it works**

Codex shows me its rounds, and talks with me directly.

The session behind it runs `python3 .claude/tools/outside-ai.py wait NN` in the background. Each turn's end wakes it, naming what Codex left.

**How it ends**

A prototype: I lock in a look, on Codex's page. The session behind it builds that look, by `prototype-lock-in` Step 5. Then it ends Codex's session: `/9-stop NN`.

Code: "When it builds" says how.

Research: Codex leaves `report.md`, as `AGENTS.md` rules under "What you leave". A library page sits in `library/`. The session behind it opens each proof it uses, by "How it is checked".

## How it comes back

Any outside AI whose work serves yours is waited on as "While it works" says. Beside the table above, two results come back.

| Work | What it leaves in its folder | Who acts on it |
|---|---|---|
| A talk with me | Its decisions, as `AGENTS.md` rules under "What you leave" | Any Claude session I send there |
| A change it was refused | A proposal, as `AGENTS.md` rules under "You are a session" | A Claude session checks it, then makes it |

## When it builds

It saves Claude's week: Codex takes a mission's many steps, and Claude a few.

**What suits it**

A small, clear change with its tests: a docs table, a missing test, a small screen. A lead may name missions that suit it, in its turn. They go to Codex on my words.

**Who writes**

Codex, in its own copy alone. `python3 .claude/tools/build-copy.py make NN` makes it, beside this project. Its lock refuses my real `code/`.

A change to my tools takes `python3 .claude/tools/fix.py copy NN` instead. Its lock refuses my live `.claude/`. It never changes a test file to pass it. Its reviewer lands it with `fix.py check NN`, then `fix.py land NN`, for `bring`.

It runs its test files there, through our test line, as `AGENTS.md` says. Its `report.md` names each file it changed, and each run.

**Who reviews**

One fresh Claude session, launched once Codex's `report.md` is written. On a plan, it is a mission waiting on the stage's Codex missions, one for all.

It reads Codex's `report.md` and `build-copy.py changes NN --diff` alone, never all Codex read.

- Right → `build-copy.py bring NN`, then it runs each changed test file in my code.
- Small faults → it mends them in the copy with Edit, then brings it in.
- Wrong → its reasons go back to Codex, once, typed by `session-message`.

Its stop commits what it brought. Then `build-copy.py end NN`.

**When Claude takes over**

Wrong a second time, or `bring` refused → the reviewer builds it itself, in my code, by `5-coder`.

Off a plan, the session holding the work launches the reviewer once Codex's `report.md` is written.

## How it is checked

Open the proof of each finding you use. Never read again all it read.

A proof does not hold → drop the finding, and say so in one line. A finding with no proof follows `.claude/rules/thinking.md`, "Unproven is a word".

A decision I made there is final, as if made here. It comes back to me in two cases alone: a file or the code contradicts it, or no words of mine stand behind it.
