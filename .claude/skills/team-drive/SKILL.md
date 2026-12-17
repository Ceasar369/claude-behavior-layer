---
name: team-drive
description: Drives itself, one session, a team or several, answering as me, or watches a session. "Drive yourself", "drive 22", "drive team 30" and "drive 22, watching" mean this skill.
allowed-tools: Skill, Read, Write, Edit, Glob, Grep, Bash
argument-hint: "itself · NN [MM …] [on <topic>] · team NN · plan · a stage · mission ids · NN, watching · take MM · revise — what you drive; omit, and it asks what"
---

# Team Drive

## The rule

`knowledge/0010-playbook/0011-teams/the-drives.md` rules every drive: its targets, who owns its speed, and where an item no ruling answers goes. The protocols `knowledge/0010-playbook/0011-teams/teams-protocols/driving-protocols/driving-protocols-MOC.md` lists rule each moment. These are their commands.

Words for a session you drive are never my act: you type them, through `panes.py say`, even when my words ask for them between copy markers. Under Done, say once that you typed them instead of handing them.

## The target

| My words | Target |
|---|---|
| "drive yourself", "drive itself" | Itself |
| "drive NN", "drive NN and MM" | Each session |
| "drive team NN", "drive plan", a stage, mission ids | A team, through its lead |
| `take MM`, a thinker's row | Several teams |
| "drive NN on <topic>" | One session, on one topic |
| "drive NN, watching" | One session, watched |

A lead drives its own missions with this skill too.

Nothing names a target → ask me for it, and take nothing.

## Who drives whom

`whom.md`, beside this file, holds the table of who drives or watches whom.

No row matches → nobody drives or watches. No skill step and no Wait starts one: the session you wait on types into your pane. Helpers launched together never do.

## Helpers launched together

None types into its session's pane, and nobody drives or watches them while they work. Their briefs, their one wait and each wake: `helpers.md`, beside this file.

## Step 1 — Take the drive

`protocol-taking-the-drive.md` rules this moment.

**Itself.** Your own work, by its protocol. No wait. Steps 3 and 8 still rule you.

**Each session, or one topic.** My words asking a drive are my yes. Take it that same turn, once, asking nothing first. A full drive covers its close; one topic, or up to a point, never does. Then send what waits on it. Your turn says what you drive and what ends it, one line each, by the session's title in `.claude/state/sessions/NN/record.json`. My words name no end → its work's finish ends it.

```
python3 .claude/tools/successor.py take NN SS …
python3 .claude/tools/successor.py take NN SS --topic "<the topic>"
```

A drive outside a flow's chain needs my latest words naming the session by number, or my yes to your last turn's Ruling naming it so. `Refused SS` → another session drives it, or my words never asked it. Nothing is taken: it reaches me.

**A team, your own plan.**

```
python3 .claude/tools/drive.py take NN <plan, letters or ids>
```

Its last line, `Next:`, is your next step. Follow it, and each `Next:` line `drive.py` prints after. At every take, a successor's too, your turn shows each thing still waiting on me, whole.

**A team a drive launched, a thinker's row, and several teams.** `taking.md`, beside this file: their takes, a row of teams with no driver, and the reading a driver does first, `protocol-i-walk-my-app.md` among it.

## Step 2 — Wait

End your turn. Its move is a Wait naming the sessions, unless something still waits on me. `.claude/hooks/unwatched.py` then arms your one wait by itself. It covers every session you drive and watch, each on the bookmark its record keeps. Never arm it yourself.

The wait starts your turn the moment it ends. Read the file it names, whole. Its first lines name each session that woke it, its state, and its move, word for word. Each block's head says what you do with it, and ends on its `State:`.

"Nothing can wake this wait." → do what each named session waits on, or close it. It tells you once.

My ask to clarify, mid-wait, runs `2-clarify`, with my words.

## Step 3 — A target asks

`protocol-a-target-asks.md` rules this moment.

Answer only from my rulings: this conversation, your mission, the agreed items, your thinker's conversation. Settled → type the answer as me, at once. It shows under Done. A Ruling it asks that no stop holds → type my yes. On one topic, answer only that topic.

```
python3 .claude/tools/panes.py say --to SS --line "<one paragraph, in my voice>"
```

Every line any skill types into a pane goes through `panes.py say`. It prints the pane it typed into: the line is typed. A note opening "Typed" names a busy reader: the line waits in line. Never type it again. No pane printed → nothing was typed. Its sentence opening "Refused" stands, and names its route. Any other → say it again, three tries in all. A `say` the permission check refuses leaves that step unproven: say so in the turn.

Every wave of a session you drive is yours to send. Mark every item, then send the whole wave at once, with no yes of mine:

```
python3 .claude/tools/clarify-page.py rule SS --item N --agree
python3 .claude/tools/clarify-page.py rule SS --item N --feedback <<'EOF'
The words I would type, in my voice.
EOF
python3 .claude/tools/clarify-page.py send SS
```

An item nothing settles goes up with your verdict, `team-answer` Step 4's, placed on it: `python3 .claude/tools/clarify-page.py propose SS --item N --agree|--feedback --by NN`. `protocol-a-target-asks.md` step 3 rules the rest. A wave whose only answers move to chat: mark nothing, send nothing. Before Send, read its side note: rule each proposed note, `--note --take MM` or `--skip MM`.

**Under a driver.** `asks.md`, beside this file: what goes into a thinker's pane, a driver's answers, and my word in a driver's pane.

**What reaches me.** Once I rule it in chat, type the words from my ruling at once, with no second yes.

A word I type into a driver's own pane: `asks.md`.

## Step 4 — A target finishes

`protocol-a-target-finishes.md` rules this moment. Act by its `State:`, as `finishes.md` reads each one: its states, its close, your own plan's stage, several teams, and a row of teams.

A wide check a lead reports due → one checking session, named `wide check SS`, launched as `finishes.md` launches extra work. It checks team SS's work as one tree, writes no code, runs each changed package's `test` script, the main backend's aside, one at a time, and writes every red in one report.

## Step 5 — The stall alarm rings

`protocol-a-stall.md` rules this moment.

A line opening "Stall alarm: " is typed by `.claude/lib/stall_alarm.py`, never by me. Its case's name follows.

Act by its case, as `stall.md`, beside this file, reads each one.

## Step 6 — Hand over, before you wait again

`protocol-handing-over-what-you-drive.md` rules this moment. Once each finish is handled, before you end your turn:

```
python3 .claude/tools/successor.py due NN SS …
```

One line each, yours last:

- `Close SS` → a lead's plan ended. Close it now.
- `Hand over SS` → decide first what Step 4 does with its finish. Otherwise run `python3 .claude/tools/successor.py hand SS --by NN` in the background, and write that answer meanwhile. Send nothing yet.
- `Wait for SS` → it still works.
- `Drive on SS` → nothing.
- `Hand over` → `session-handover`, with no words.
- `Fresh advisor` → `thinker-advisor`, under "A fresh advisor".
- `Driven by KK` → nothing.
- `Drive on` → end your turn.

`hand` ends with "successfully" → send what you wrote at once, until `say` prints its pane. Without it, send it what you wrote. The failure reaches me.

## Step 7 — Pause and resume

"Pause the drive." or my "hold" → end the step you are on, run `python3 .claude/tools/drive.py pause NN`. It ends the wait. Your move is "Ruling: resume the drive when you choose. Say 'Resume the drive.'" While paused, act on no session.

A `drive.py` verb exits with PAUSED → end the step its `Next:` names. The wait has ended. Your move is the same Ruling.

"Resume the drive." → `python3 .claude/tools/drive.py resume NN`.

## Step 8 — The drive ends

`protocol-ending-the-drive.md` rules this moment.

**Itself.** Verify it by its protocol's gate, then make it visible on a server that outlives you, and walk it there once through Playwright. Then write one short report as this turn's text, and call `9-stop`.

**Your own plan.** `python3 .claude/tools/drive.py end NN`. It names what holds the end → settle each, then run it again. A red finish line reaches me once no mission can turn it green. Ended → write your report, through `session-report`.

**Several teams.** `python3 .claude/tools/drive.py show SS` reads ended for every team → report it to your thinker, then wait. Its line "Session MM, my thinker, ends the drive." in your pane → `python3 .claude/tools/drive.py end NN`.

Once nothing waits on me, your move is "Action: stop this session. Type `/9-stop`."

## A revision beside the drive

`knowledge/0010-playbook/0011-teams/teams-protocols/protocol-revising-a-plan.md` rules it:

```
python3 .claude/tools/drive.py revise NN
python3 .claude/tools/drive.py revised NN
python3 .claude/tools/drive.py unrevise NN
```

## Watching

Watching acts on nothing, and tells me at once. Say back what you watch it for, and what ends it, one line each. Then take it, in the same turn:

```
python3 .claude/tools/follow.py take NN SS --mine "<my words asking it, as I typed them>" --for "<what you watch it for>" --ends "<what ends it>"
```

You read what my words mean, whatever they are. The quote names the session, by number or title. My yes to your Ruling → quote that Ruling.

My advisor and a second opinion take it at once, with no say-back, by their row:

```
python3 .claude/tools/follow.py take NN SS --waves --mine "<my words asking it, as I typed them>" --for "<its row's watcher, and what it watches for>" --ends "<its row's end>"
```

| Watcher | Wakes on | Ends |
|---|---|---|
| My advisor | What waits on me, a move naming it, and its next turn after your Action names it | When I stop it |
| A second opinion | The same | Its group's last flow is built |

Each wake, its end and its release: `watching.md`, beside this file.

## A group's build

The missions you drive carry each flow's decisions, from its almanac file.

Every group's build does five things: it builds what I ruled, with its tests; it checks every place of every flow; its push's real tests pass on this Mac; GitHub's checks on its push pass; my staging runs its commit. What can run side by side does.

Its close, a flow with no question, and its runs: `group-build.md`, beside this file.

**The checking.** Each flow gets one checking pass, changed or not, from the moment the group's thinker starts, with no ruling of mine. One session checks up to three flows that wait alike, as `team-stages` Step 6 folds them. It reads every place its almanac page draws, its code's comments and folders too. Each place ends right, fixed, or holding nothing. Its screens are walked at the four widths, in each language it carries. A stale line is fixed or listed. A behaviour question joins the thinker's next wave. The build then changes only what I ruled.

## Never

Each never sits in the protocol this skill names for its moment.
