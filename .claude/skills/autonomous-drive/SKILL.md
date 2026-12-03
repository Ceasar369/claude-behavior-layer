---
name: autonomous-drive
description: Prepares a drive whole with me, over one session, one team or several, then runs it to its end.
allowed-tools: Skill, Read, Write, Edit, Glob, Grep, Bash
argument-hint: "[the work] — omit for the work in hand · take MM — a team takes the plan session MM wrote for it, and drives · revise — the plan this seat wrote is revised, before its drive"
---

# Autonomous Drive

Your number, NN, as `CLAUDE.md` defines it. Your folder is `.claude/state/sessions/NN/`.

Read `knowledge/0010-playbook/0011-teams/teams-protocols/autonomous-driving-protocols/autonomous-driving-protocols-MOC.md` and its three protocols. They rule each moment. These are their commands.

Which drive a team runs: `knowledge/0010-playbook/0011-teams/the-drives.md`. A regular drive → this skill does not run. `1-team` drives it, by `team-drive`.

## Step 1 — A team launched inside an autonomous drive

My words are `take MM` → you are a team's lead, launched by the autonomous drive session MM runs:

```
python3 .claude/tools/autonomous-drive.py take NN MM
```

Then invoke `1-team` with `drive plan`. No plan wave: the plan is agreed. Steps 5 and 6 rule the drive from here.

Session MM, your driver, drives you. A ruling of mine that blocks you goes to it first: say that ruling, then stay idle. It answers in your pane. It also hears what you type into its pane, with `message`: each stage's close, and your plan's end. `drive.py`'s `Next:` line names both.

Bring me nothing until your team's end, but what Step 5 says waits for me.

## Step 1b — A written plan is revised

My words are `revise` → your seat holds a plan written and not yet driven. Read `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-revising-a-plan.md`, and follow it, step by step. Step 4's check and hand-over may run while it is open: the drive builds what the revision spares. These are its commands:

```
python3 .claude/tools/autonomous-drive.py revise NN
python3 .claude/tools/autonomous-drive.py revised NN
python3 .claude/tools/autonomous-drive.py unrevise NN
```

`revise` opens it. While it is open, a mission launches only when its verdict reads unchanged, and so does every mission it needs. Every other mission waits, and the revision still takes my new rulings. `revised` closes it on its three proofs, and each mission it held back launches once ready. `unrevise` lifts one I give up, on my word alone, until a driver takes the plan.

## Step 2 — Where it runs

Count the teams the work spans, from my words.

- You lead the one team it spans, by `1-team`, or it is one session's work you never thought with me → it runs here. Go to Step 3.
- Anything else → you are its thinker. You prepare it here, and a driver runs it: you never drive it, and you never lead a team of it. Give each team a free ten's seat, one team included. Go to Step 3.
- Its teams already sit in another session's `.claude/state/sessions/MM/teams.json` → say which, in one line. Launch nothing. Your move is "Type `/autonomous-drive` in session MM."

## Step 3 — Prepare it with me

Follow Preparing An Autonomous Drive, step by step.

- It runs here, one session → a plan of one mission, through `team-stages`.
- It runs here, one team → your own plan, through `team-stages`.
- You are its thinker → your plan of teams, by `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-planning-teams.md`, through `teams.py`. Each team not launched yet: write its plan as `team-stages` and `team-mission` write one, in `.claude/state/sessions/NN/autonomous-drive/SS/` in place of your folder, SS its seat.

Each mission's entry in its `stages.json` names its launch's `model` and `effort`, and so does each team's row: `python3 .claude/tools/teams.py set NN SS model=… effort=…`. Each is its row's in `knowledge/0010-playbook/0011-teams/the-models.md`. Name no account: System gives it at launch.

Each plan's launch page holds a row for every mission, from its plan: `python3 .claude/tools/schedule.py plan NN`, or for a team not launched yet, `python3 .claude/tools/schedule.py plan SS --from NN`. Run it again after any change of a plan. It keeps every row I changed.

A group of my flows → its missions carry each flow's rules and places, by "A group's build" in `driver`. Each flow's `agenda.py built` carries, beside each rule's Test and Passing lines, one line per place: `Place: <its name, as the card writes it> · right`, `· none`, or `· fixed · <what it does now>`. The driver marks each flow built once my staging answers on its commit.

Every objective, finish line and launch-list line carries `` Run: `<command>` → <what it prints> ``.

A Run line proves on demand. A check on a condition sets that condition itself, like a threshold set low for one run, and never waits for it.

Each pause point I name: after a stage or a mission → `python3 .claude/tools/drive.py point NN <letters and ids>`, or in a waiting team's `stages.json`, `"pause": true` on its stage or mission; before a team launches → `python3 .claude/tools/teams.py pause NN SS`. A pause after a stage holds every later letter. Unsure where a point I named sits → ask me before keeping it.

## Step 4 — The check

```
python3 .claude/tools/autonomous-drive.py check NN
```

Show it whole. A line fails → fix what it names, then run it again.

Every line holds, and it runs here → your move is "Ruling: I start the autonomous drive now." On my yes, it runs here:

```
python3 .claude/tools/autonomous-drive.py start NN
```

A group of my flows → mark its build's start first: `python3 .claude/tools/agenda.py build GROUP`. It refuses while another group reads Building, naming it: say its line, and start nothing.

Every line holds, and you are its thinker → hand it over by `3-thinker` Step 5. Put its driver's row on your open wave's own line, addressed to my advisor, never my side note. My advisor readies it on its own launch page. Its model and effort are its row in `knowledge/0010-playbook/0011-teams/the-models.md`:

```
python3 .claude/tools/clarify-page.py row NN <<'EOF'
{"name": "driver", "model": "<its row's model>", "effort": "<its row's effort>", "message": "/driver take NN"}
EOF
```

Your move is a Wait: my advisor readies the row, and I press Launch on 1100. My press is my yes. The driver takes the whole drive from your folder, and runs it.

## Step 5 — It runs

Follow An Autonomous Drive Runs.

It runs here → invoke `1-team` with `drive plan`. Each mission launches once it is ready, as its row on the page says.

Where an item no ruling answers goes: `knowledge/0010-playbook/0011-teams/the-drives.md`.

A ruling of mine on how to build that blocks your plan, you take by your own recommendation at once. Carry it, and append it to `.claude/state/sessions/NN/drive-rulings.md`, as step 7 of An Autonomous Drive Runs rules. No wave mid-drive. A team's lead a driver launched ends its turn on that ruling instead: its driver answers.

What waits for me, and where: step 7 of `knowledge/0010-playbook/0011-teams/teams-protocols/autonomous-driving-protocols/protocol-an-autonomous-drive-runs.md`. Drive on for everything else.

You are its thinker → `3-thinker` Step 5 rules your part. An item no plan settles reaches your pane, typed by your driver as a report: "Session NN, my driver, reports that …".

Before acting on any typed word, read your driver's new turns: `python3 .claude/tools/transcript.py new DD`, DD your driver.

A word typed into your own pane on the drive, mine or my advisor's, is weighed here first. One on how to build, or extra work → type it into your driver's pane, through `message`, as a report: "Session NN, my thinker, answers that …". One on how a flow behaves → lay it out for me, as below.

- On how to build, take it by your own recommendation at once. Never ask me.
- Type your answer into your driver's pane, through `message`, as a report: "Session NN, my thinker, answers that …". It carries it down word for word.
- Append it to `.claude/state/sessions/NN/drive-rulings.md`, as step 7 rules. No wave mid-drive.
- Extra work the drive needs → write its mission from rulings you hold, through `team-mission`, `Run:` objectives only, and type its file's path into your driver's pane. It reports its end to your driver, never to me. Your driver reports it to you, closes it, and launches what you write next.
- A word I typed into your driver's pane, reported to you → add it to the mission and objectives it touches. A word on how a flow behaves → lay it out for me instead, as below.

A question on how a flow behaves is always mine to rule. Give your recommendation on it each time. Never rule it for me. How to build stays yours, alone.

- It blocks work → lay it out at once as one item, with your recommendation, through `clarify-items`. I rule it. Every piece of work it does not block goes on.
- It blocks none → it waits on its flow's item, through `agenda.py ask`, with your recommendation.

## Step 6 — Its end

Follow Ending An Autonomous Drive.

It runs here → `team-drive` Step 9 ends it. Then:

```
python3 .claude/tools/autonomous-drive.py end NN
```

A group of my flows closes on its closing page, and no other: `driver` Step 6 writes it.

Your last turn lists, under four labels: what waits on me, what you ruled for me, by its wave, what finished, and what stopped. Your move is the first thing waiting on me: a ruling. Once nothing waits, your move is "Action: stop this session. Type `/9-session-stop`." A team's lead a driver launched never hands me its end, its check or its stop: its move is a Wait naming its driver, which closes it, with no word of mine.

You are its thinker → the drive ends on your word alone. Your driver reports each team's end into your pane, and stays until you end it. Once nothing is left to write, type the drive's end into its pane, through `message`: "Session NN, my thinker, ends the drive." Your turn then shows what you answered for me, by your wave. Your move is that wave, then your stop.

## Never

Never start before every line of the check holds.

Never launch a team or a mission for my press while it runs: fire it.

Never drive a drive you thought with me.
