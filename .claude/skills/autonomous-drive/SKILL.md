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

`python3 .claude/tools/autonomous-drive.py thinker NN` names your thinker. MM's record reads a chain, `"chain"` in its `autonomous-drive/drive.json` → MM is my advisor's seat, which owns the row's speed and drives you once it takes you: Step 4c. A lead nobody drives hands itself over, as `session-control` Step 3 says.

Otherwise session MM, your driver, drives you. It hears your acts, typed into its pane with `message`: each stage's close, and your plan's end. `drive.py`'s `Next:` line names both. Questions go by `team-drive` Step 4b: you answer all your plan and my rules hold, and only a behaviour no rule settles goes up, straight into your thinker's pane. You never stay idle on one.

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

## Step 4b — Teams in a row take no driver

Its teams run one after another, so each one's push launches the next → no driver's row. My advisor's seat, 01, holds the row of teams. My advisor, in its own pane:

```
python3 .claude/tools/autonomous-drive.py chain 01 NN
python3 .claude/tools/autonomous-drive.py seat 01 SS
python3 .claude/tools/autonomous-drive.py row 01 SS
```

`chain` moves the plan of teams and the record there. `seat` puts each team's plan in its own seat's folder, once per team not launched. `row` puts the first team's row on my advisor's page. My press launches it.

Several teams run together → a driver, by Step 4.

## Step 4c — A lead in a row of teams

You carry your own team to its push, and you launch the next team. My advisor's seat holds the record, and owns the row's speed. A hold or a resume is typed into your pane: `team-drive` Step 8.

Your push reads green, on GitHub and on the real tests it starts → run:

```
python3 .claude/tools/autonomous-drive.py next NN
```

- It lists red lines → run each command, mark it green as it prints, then run it again.
- It puts the next team's row on your page → run the fire it names, as `driver` Step 2 does.
- It exits with `lib/drive.py`'s PAUSED code → the next team waits for my word: your move is the Ruling `team-drive` Step 8 gives.
- It says no team waits after yours → you are the row's last.

Your push is not green → launch nothing. The red goes by `team-drive` Step 4b.

## Step 5 — It runs

Follow An Autonomous Drive Runs.

It runs here → invoke `1-team` with `drive plan`. Each mission launches once it is ready, as its row on the page says.

Where an item no ruling answers goes: `knowledge/0010-playbook/0011-teams/the-drives.md`.

A ruling of mine on how to build that blocks your plan, you take by your own recommendation at once. Carry it, and append it to `.claude/state/sessions/NN/drive-rulings.md`, as step 7 of An Autonomous Drive Runs rules. No wave mid-drive. A team's lead a driver launched follows `team-drive` Step 4b instead.

What waits for me, and where: step 7 of `knowledge/0010-playbook/0011-teams/teams-protocols/autonomous-driving-protocols/protocol-an-autonomous-drive-runs.md`. Drive on for everything else.

You are its thinker → `3-thinker` Step 5 rules your part. A behaviour no rule settles reaches your pane, typed by a team's lead: "Session SS, my team's lead, asks …". Type your answer straight into that lead's pane, through `message`: "Session NN, my thinker, answers that …". An act, or an item of work with no lead, reaches you from your driver, "Session NN, my driver, reports that …": answer that one in your driver's pane.

A lead's stage close brings one file of points. Read it whole, and answer it in one turn, in one message, in that lead's pane: what each mission not launched yet needs of it, or that it stands.

A lead asks you to split a mission past 70 percent of its context → type into that lead's pane what the mission still finishes, and the path of one new mission holding the rest, through `team-mission`, placed by need.

Before acting on any typed word, read its sender's new turns: `python3 .claude/tools/transcript.py new SS`, SS the lead or the driver that typed it.

A word typed into your own pane on the drive, mine or my advisor's, is weighed here first. One on how to build, or extra work → type it into your driver's pane, through `message`, as a report: "Session NN, my thinker, answers that …". One on how a flow behaves → lay it out for me, as below.

- On how to build, take it by your own recommendation at once. Never ask me.
- Type your answer into the pane that asked, through `message`, as a report: "Session NN, my thinker, answers that …". A lead or your driver carries it down word for word.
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

In a row of teams, my advisor's pane takes the drive's end, and the last team's lead reports its push to you. Each lead stays in its seat until then.

You are its thinker → the drive ends on your word alone. Your driver reports each team's end into your pane, and stays until you end it. Once nothing is left to write, type the drive's end into its pane, through `message`: "Session NN, my thinker, ends the drive." Your turn then shows what you answered for me, by your wave. Your move is that wave, then your stop.

## Never

Never start before every line of the check holds.

Never launch a team or a mission for my press while it runs: fire it.

Never drive a drive you thought with me.
