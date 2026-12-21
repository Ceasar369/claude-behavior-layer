# Protocol — A Final Check

Up: [[mission-protocols-MOC|Mission Protocols]]

When a mission is its stage's tester: it opens once each builder of the stage is marked whole, and tests their pieces together for the first time.
Run by: `team-stages`, `team-mission`.

## What you read

- Each builder's objectives and findings, never its whole code.
- The rulings the team serves.

## The steps, in order

1. Start each server the tests and walks need.
2. List what each builder changed: `python3 .claude/tools/coder-check.py open <its number>`. Then run each of these once:
   - Each test file changed, and each one reading what changed, as [[the-tools|The Tools]] runs one file alone.
   - Types and style, once for each part changed.
   - Each builder's steps files: walked by this project's own walker, when it has one. A path the stage's screen check passed is not walked again.
   - One real case, whole, on our local sandbox.
3. Something fails → tell the builder who wrote it, once, with all its faults: each file, and the line it printed. `python3 .claude/tools/panes.py say --to <its number> --line "Your code fails my run: …"`. Refused → your lead types it. Its builder closed already → you mend it.
4. End your turn on a Wait naming each builder that mends. It types back once mended. Rerun only what reads what it mended.
5. The team's last tester, code and docs all in → mark each ruling of the team's `rulings.md`, one by one: built, with its proof, or missing. Search each old name everywhere, never in listed files alone. A missing one my words already answer → build it, then prove it. Any other comes to me.
6. All green → type each builder "You are green. Close your mission.", then close yours.

Codex built some of it → review that code too: [[protocol-an-outside-ai|An Outside AI]].

## What you prove

- Each test file named above passes, run together.
- Each part passes its types and style.
- The real case holds, its figures quoted.
- Each fault is closed by its own test, run again.

## What you never touch

- A test, only to make it pass.
- Another team's fault. Name it.
- New behaviour. It comes to me, or becomes a mission.
