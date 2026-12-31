# Protocol — A Final Check

Up: [[mission-protocols-MOC|Mission Protocols]]

When a mission is its stage's tester: its one fresh reader, in two passes. It opens once each builder of the stage is marked whole, and tests their pieces together for the first time.
Run by: `team-stages`, `team-mission`.

## What you read

- Each builder's objectives, findings and whole work, its code too.
- The rulings the team serves.

## The steps, in order

1. Start each server the tests and walks need.
2. Read the whole work, once. List what each builder changed: `python3 .claude/tools/coder-check.py open <its number>`. Then run each of these once:
   - Each test file changed, and each one reading what changed, as [[the-tools|The Tools]] runs one file alone.
   - Types and style, once for each part changed.
   - Each builder's steps files: walked by this project's own walker, when it has one. A path a screen check passed is not walked again.
   - One real case, whole, on our local sandbox.
3. Type each builder every fault you prove, in one message: each file, and the line it printed. `python3 .claude/tools/panes.py say --to <its number> --line "Your code fails my run: …"`. Refused → your lead types it. Its builder closed already → you mend it. Each fault joins its builder's list, and is repaired with its test. One older than the mission goes as [[the-mission-rules|The Mission Rules]] rules.
4. End your turn on a Wait naming each builder that mends. It types back once mended.
5. Read the repairs alone, once, and run again what reads them. Type what you prove there, as step 3 says. Each builder repairs it, with its test. Nobody reads again: those last repairs hold on their own tests, run by their builder.
6. The team's last tester, code and docs all in → mark each ruling of the team's `rulings.md`, one by one: built, with its proof, or missing. Search each old name everywhere, never in listed files alone. A missing one my words already answer → build it, then prove it. Any other comes to me.
7. All green → type each builder "You are green. Close your mission.", then close yours.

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
