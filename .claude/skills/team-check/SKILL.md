---
name: team-check
description: Verifies one session's reported work on disk, and says in chat, and on the page, whether it holds.
allowed-tools: Read, Glob, Grep, Write, Edit
argument-hint: "A1 or 21 — the mission, or its session; omit for the session my words name"
---

# Team Check

## Step 1 — Take the session

Your number, MM, as `CLAUDE.md` defines it.

Take the session as `team-answer` Step 1 does.

Its answer opens "# Holds: its own proofs pass" → it closed itself, every `Run:` line proven by `mission-close.py`. Read its report in `.claude/state/sessions/MM/reports/<id>/`, then Step 5. Step 3's runs are done. A fault → a small mission joins the plan, through `team-stages`. A helper or a builder, on no plan: its title is its `<id>`, and its "Each line" must prove all its "Asked" sets. A fault → a fresh session mends it.

## Step 2 — Read its report

Your old `.claude/state/sessions/MM/answers/<id>.md` names its bookmark in its headline, after `read to`. Call it T.

```
python3 .claude/tools/transcript.py new NN --since T
```

It prints every turn after T, then the next bookmark. Its last session turn is its report, or names the file holding it, its own or the one `mission-close.py` wrote. No old answer → no `--since`.

Another company's AI → its report is `.claude/state/sessions/NN/report.md`.

## Step 3 — Re-run what nothing proves

Ask which test files its own runs prove: each its report or its Run lines name.

```
python3 .claude/tools/proven.py files NN <each test file, from the project's root>
```

A `proven` file is not run again: its session's green stands, and nothing it reads changed since, by anyone. A `run it` file is re-run, read-only. Never a whole folder, never a browser walk. A package's types and style: `python3 .claude/tools/proven.py checks <its folder>`, the same way.

Run the guard files of what it changed: `python3 .claude/tools/proven.py guards <each path its report says it changed>` prints each command, run once. A guard's red on a file this mission wrote → not done. On another session's file → it holds, and your answer names the file and line.

Every other claim its report makes is read on disk: its files, and the output it pastes.

Its objectives file sits beside its mission, `missions/<id>-objectives.md`. One line not holding → not done. Each kind:

- A `Run:` line running test files, types or style alone, each `proven`, holds on its `Shown:`.
- Any other `Run:` line: run its command again, as the line writes it. It prints anything other than what the line says, or its `Shown:` quotes what it never printed → that line is not done.
- A `Run:` line whose command writes is never run: that line is not done.
- A `Yours:` line holds once the wave its `Shown:` names reads my agree on that item, or my feedback asking a proof, and that proof holds on disk.
- A lock-in line, its `Shown:` quoting my lock-in line, holds once the session's transcript holds that line as my turn.

A session that ran a helper holds only once its helper's checks pass too, and the helper is stopped.

A mission folding several checks is read flow by flow, each under its own heading in its objectives. One flow not done, the others holding → the answer says "flow X leaves the fold". Its lead joins that flow to the plan, as a mission of its own. The other flows' lines stay marked, and are not run again.

In a plan holding numbers, your answer and your turns name the mission by its number: `python3 .claude/tools/needs.py show MM` prints it beside its id. Each file and command still takes the id.

A prototype mission holds once `code/prototypes/<subject>/` keeps one generation with one variation, and its route renders on the prototypes app, on the port `python3 .claude/tools/prototype.py status NN` prints.

Never write in its folder.

## Step 4 — Write the answer

Write `.claude/state/sessions/MM/answers/<id>.md` with the Write tool.

```
# Holds: I stop B1 · read to 2026-09-24T15:02:11
## Your moves
- 43 of 43 tests pass.
- The spec check passes, in its pasted output.
```

Line one is the verdict, "Holds: I stop B1" or "Not done: " and what is missing, then `read to` and the bookmark `new` printed.

`## Your moves` comes first. It holds → it carries no stop: you type it, by Step 6. Its work leaves steps for my hands → those steps alone sit under Your moves. Not done → its move sends the exact fixes to its session, as `> ` lines.

One bullet per check, with its proof.

Not done → one `##` per fix after the checks, with its why.

A `> ` line goes to the session word for word. I never paste it. `.claude/moments/writing.md` rules its voice, under "Writing for another reader".

## Step 5 — Carry what it taught

Its report hands something to a mission needing it → add it to that mission's notes, one bullet.

A stale line it names, a stand-in it built, or a building choice you took for it, that blocks no mission → it waits for the stage's close, and nobody above you hears it now:

```
python3 .claude/tools/drive.py batch MM <id> <<'EOF'
<each, with its file and line>
EOF
```

One that blocks a mission goes up at once, by `team-drive` Step 3.

It holds → read my plan's finish list: `python3 .claude/tools/drive.py show MM`. Your proof shows a line holding → turn it green, that proof on stdin:

```
python3 .claude/tools/drive.py green MM <its number> <<'EOF'
<the proof>
EOF
```

Say how many are green.

## Step 6 — Say it

Lay the answer out in chat: its verdict, each check with its proof, and its moves.

Who stops a checked mission: axiom 3 of `knowledge/0010-playbook/0011-teams/the-teams-axioms.md`. It holds, and its stop is yours → stop it through `9-stop`. Its stop shows under Done.

In a drive, your verdict returns to `1-team` Step 8. It stops the session, or sends the fixes. Steps left to my hands reach me by `team-drive` Step 3. A session you drive gets its words typed, never handed, as `.claude/moments/talking.md` sets under Your move.

Outside a drive, I asked for your help, never your hands, but for a held mission's stop. I send each other move myself, from 1100.

There, your move is "Action: on 1100, send session NN the fixes." when it does not hold. It rules the verdict.

It holds, and its work leaves steps for my hands → lay them out whole first, each with its clicks, its copy block inside it. Your move then reads "Action: do steps 1 to N above. Then tell me they are done." Your stop of session NN follows my word.

## Never

Never fix its work.
