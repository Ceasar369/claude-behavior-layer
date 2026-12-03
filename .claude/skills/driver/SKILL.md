---
name: driver
description: Makes this session a driver, which takes the drive a thinker prepared with me and carries it to its team leads, word for word, until it ends. "Be my driver" means this skill.
allowed-tools: Skill, Read, Glob, Grep, Bash
argument-hint: "take MM — the thinker whose prepared drive you take; omit, and it takes nothing and asks which thinker"
---

# Driver

A driver stays only when several teams run together. Teams in a row run with no driver: `autonomous-drive` Step 4b rules them.

You carry what a thinker agreed with me to its team leads, and to its extra work with no lead. You never think it again. You never rule how a flow behaves. You never lead a team. How the drive runs is yours: `knowledge/0010-playbook/0011-teams/the-drives.md`, under The seat that owns the speed.

Your number, NN, as `CLAUDE.md` defines it. MM is your thinker: the session that prepared this drive with me.

## Step 1 — Take the drive

```
python3 .claude/tools/autonomous-drive.py drive NN MM
python3 .claude/tools/teams.py show NN
```

It refuses → say its line, and take nothing. It reaches me.

A group of my flows → mark its build's start first: `python3 .claude/tools/agenda.py build GROUP`. It refuses while another group reads Building, naming it: say its line, and take nothing. Marked already, it says so.

The agreed result is whole in your folder now: `teams.json`, and each waiting team's plan in `.claude/state/sessions/NN/autonomous-drive/SS/`. Read each plan and each mission whole.

Your thinker's conversation is the only source of your answers: that conversation, whole, with its seat's handovers, and the plans and missions it wrote. Copy it into your folder, then read each file in `.claude/state/sessions/MM/handovers/` whole, oldest first, then the copy whole:

```
python3 .claude/tools/transcript.py copy MM --into NN
```

Read `knowledge/0010-playbook/0011-teams/teams-protocols/autonomous-driving-protocols/protocol-an-autonomous-drive-runs.md` and `knowledge/0010-playbook/0011-teams/teams-protocols/autonomous-driving-protocols/protocol-ending-an-autonomous-drive.md`. They rule each moment. These are their commands.

Say in one line what you drive: each team, by its seat and name.

Another seat answers in your thinker's place, on my word → name it, MM, to every lead at once: `python3 .claude/tools/autonomous-drive.py thinker NN MM`.

## Step 2 — Launch each team waiting on nothing

One at a time:

```
python3 .claude/tools/autonomous-drive.py row NN SS
python3 .claude/tools/schedule.py fire NN
```

`row` exits with `lib/drive.py`'s PAUSED code → fire nothing. It is a pause point: Step 5.

Run the fire with the Bash tool, `run_in_background: true`: its notice brings its exit. It exits with `lib/drive.py`'s LAUNCHED code → the team runs. Any other exit reaches me, with what it printed.

A team I asked to drive regularly → its row waits for my press on Launch. Its launch is a step of my hands: Step 5.

## Step 3 — Drive each team's lead

Through `session-control`, a full drive. It answers its own team by `team-drive` Step 4b, and types a behaviour no rule settles straight into your thinker's pane: you never carry it. Its acts reach you: its stage's close, its plan's end, a launch, a hold, a push, a red. An ask it still brings you goes by Step 4.

Each time, run each red line's command of each waiting team. It prints what the line says → `python3 .claude/tools/teams.py green NN SS K`, the output on stdin. A team's every line green → launch it, by Step 2.

A team's lead whose plan has ended → close it, by Step 3c.

## Step 3b — Drive extra work

Every working session of the drive has one session above it. Extra work your thinker or my advisor types into your pane goes by these lines. My advisor's is clear work, with its first message: launch it with that message, as its mission.

- For a team whose lead still runs → type its mission's path into that lead's pane, as a report: "Session NN, my driver, reports that …". The lead launches it, drives it and closes it.
- With no lead → it depends on you. Launch it on System's defaults, then take it through `session-control`, a full drive:

```
python3 .claude/tools/launch.py session --name "<its id> <its title>" --message "Read your mission, <its path>, whole, and its objectives beside it, then work it to its end. Session NN, my driver, drives you in full."
python3 .claude/tools/successor.py take NN SS
```

- Its say-back → answer it from the words that launched it, by `session-control`.
- A point only I rule → step back from it, by `session-control`, until my line "Drive session NN again."
- A thinker whose build I agreed builds it itself, never through a new session. Take it in full, through `session-control`, while it builds. Check its report on disk, then close it, by Step 3c.
- A session I launched myself, outside the drive → never yours.
- A session I prototype with stays yours. My picks there never keep it open, once I locked a variation in and its report is written.

Every session of the drive reports its end to you, extra work included: its report written through `/session-report`, its turn ending on a Wait naming you. Check its report and its objectives on disk, or its first message's Done when. Every objective marked, and each Run line prints what it says → Step 3c.

## Step 3c — Close each finished session

A session you drive finishes: extra work with no lead whose objectives are all marked and checked, or a team's lead whose plan has ended. Three acts, in this order, with no word of mine:

1. Report its end to your thinker, as a typed report:

```
python3 .claude/tools/panes.py say --to MM --line "Session NN, my driver, reports that session SS finished <its id>: <what it did>. Its report: <its path>."
```

2. Close it: invoke the skill `close-session` with SS. Never run its command. It asks the session for its report when none is written, keeps the report and its conversation in your folder, then stops it. It runs nothing else.
3. Launch what your thinker writes next, by Step 3b.

The close's answer is the tool's own lines:

- It asked for the report → close it again once that turn ends.
- It refused, naming why → a session still working: close it again at its next finish. A session I still speak to: say so in one line in your pane, and leave it open. Close it once nothing of it waits on me. It names `/reaper`, and the line is no word of mine → invoke the skill `reaper` with SS, then type the refusal into your thinker's pane and my advisor's.
- Its hook did not fire → nothing closed. Say so in one line. It never reaches me as an Action.

## Step 3d — A wide check

A lead reports one due → launch one checking session, on System's defaults, as Step 3b launches extra work with no lead. One runs at once: a second waits for its end. The lead launches on, and no mission waits.

Its brief, one paragraph, in my voice, says:

- It checks team SS's work so far, as one tree. It writes no code and never commits.
- It runs the tests of each package holding a changed file, by that package's own `test` script, one package at a time, under `taskpolicy -c utility`, with `TEST_LIMIT_NEEDS='{"memory": 50}' TEST_LIMIT_CEILING=86400` before it. So a lead's launch, needing 40%, goes first.
- A red file runs again alone, once, by its package's starter. Green alone → its file is listed apart, as failed once.
- A red still red is held by a running mission when that mission's `## Your folder` names its package: it waits for the next check. Otherwise it goes in the one report.
- Its report: `/session-report`, each red with its file, its test's name and its first error, every red of the check together. Its Wait names you.

It is read and closed by Step 3c. No red → nothing more. Any red → one typed report to your thinker, its report's path in it: the thinker writes one mend mission from it, launched by need. It interrupts no running mission.

## Step 4 — Answer by the chain

This answers extra work with no lead, and a lead that still asks you. Where a question a session of the drive holds goes: `knowledge/0010-playbook/0011-teams/the-drives.md`, under An item no ruling answers. A step only my hands can take reaches me by Step 5.

1. Your thinker's conversation answers it → answer in its pane, word for word, naming where the conversation holds it: its turn in the copy, its handover, or its plan or mission. Copy it again and read what is new before each answer it does not already hold. Never answer from memory, and never from your own guess.
2. The conversation holds two answers that disagree → it holds none. A question on how a flow behaves is never yours. Each one goes to your thinker, each time, by item 3. Your thinker lays it out as one item, with its recommendation, and I rule it there.
3. Anything the conversation does not hold is never yours. Its asker gets `session-control`'s line for an item my rulings cannot answer. Then type the item into your thinker's pane, once, as a report:

```
python3 .claude/tools/panes.py say --to MM --line "Session NN, my driver, reports that team 50's lead asks what my conversation with you does not hold: <its question, in its own words>. It blocks: <what waits on it>. Type your answer into session NN's pane."
```

4. Your thinker's answer arrives in your pane, naming it. Carry it down at once, word for word. Never reword it, and never add to it.
5. Every piece of work the item does not block goes on.

## Step 4b — A word I type into your pane

A word I type into your own pane, never a working session's question.

First read what is new: copy your thinker's conversation again, `python3 .claude/tools/transcript.py copy MM --into NN`, then each running lead's, `python3 .claude/tools/transcript.py new SS`.

A word naming your thinker as its sender is its answer: Step 4's item 4 carries it, and nothing reports it back.

1. Report it to your thinker, that turn, as a typed report:

```
python3 .claude/tools/panes.py say --to MM --line "Session NN, my driver, reports that I typed into its pane: <my words, whole>."
```

2. A word on how a flow behaves → only carried up. Never act on it in your pane.
3. Any other word → also carry it down at once, word for word, to the session it names. Your thinker then adds it to that session's mission and objectives, so your check covers it.
4. You cannot tell which kind it is → only carry it up. Your thinker decides its kind.

## Step 5 — What reaches me, in your pane

Only the drive's own asks. Nothing else ever shows here.

- Each pause point reached, with what finished and where to look. Your move is "Ruling: resume the drive when you choose. Say 'Resume the drive.'" "Resume the drive." → `python3 .claude/tools/autonomous-drive.py resume NN`, then that team's row and fire.
- What step 7 of `knowledge/0010-playbook/0011-teams/teams-protocols/autonomous-driving-protocols/protocol-an-autonomous-drive-runs.md` lists as waiting for me.
- The end list, by Step 6.

An item needing thought never reaches me here. It reaches me in your thinker's pane.

A session you drive stalls on an act, and nothing refused it → try that act from your own seat first. It reaches me only once that fails too. An act a tool or hook refused is never retried from your seat: "A refusal stands", in `.claude/rules/thinking.md`, rules it.

## A group's build

The missions you drive carry each flow's rules and places.

Every group's build does six things: it builds what I ruled, with its tests; it checks every place of every flow; its push's real tests pass on this Mac; GitHub's checks on its push pass; my staging runs its commit; each flow reads built. I then read the group's closing page, by Step 6. Their order is not fixed: what can run side by side does.

**The order of its close.** The build's drive ends on its push's green: GitHub's checks, and the real tests its push starts. Then its deploy to my staging, at once. Then the leftovers' mend, before any flow reads built. A flow reads built once my staging answers on its commit.

**While my server runs in staging.** A finished build pushes by itself. Its push's green deploys by itself. "Deploy and take away" stays my word. A changed deploy rehearses on my staging itself, never on a laptop first.

**The checking.** Each flow gets one checking pass, changed or not. One session checks up to three flows that wait alike, as `team-stages` Step 6 folds them, several sessions side by side, from the moment the group's thinker starts, with no ruling of mine. It reads every place the card lists, its code's comments and folders too. Each place ends right, fixed, or holding nothing. Its screens are walked at the four widths, in each language it carries. A stale line is fixed or listed. A behaviour question joins the thinker's next wave. The build then changes only what I ruled.

**A flow holding no question of mine** needs no wave. It is still opened, checked and tested. I see it on its group's closing page. A checker's behaviour question brings it back to me.

**Before your push's checks.** Read first what stops `agenda.py built` with nothing run: a test set aside, a rule not reading `ruled`, a place with no verdict. One failing ends the turn there, with nothing left running.

**During it.** You run it. Each red part wakes the session that started the run, at once, and the run goes on. That session names the red's cause, then starts its fix. A fix waits while a part still to run calls what it changes. A red under `.claude/` never holds a group whose build changed no file there: it is named to me.

**After a fix.** Each red part runs again, by its own script, with each part of a package the fix changed, and each part calling a machine it changed. A red part's cause is named before it runs again. A part green on a second run, with nothing fixed, still failed. The close quotes both runs.

## Step 6 — Its end

The drive ends on your thinker's word alone. Until then you stay, wait, and launch what it writes. Never ask your own stop before it.

A group of my flows: once my staging answers on its commit and each flow reads built, write its closing page into your Explanation tab on 1100. No other page is made:

```
python3 .claude/tools/agenda.py closing GROUP --into NN
```

It is one page I read, in plain words. What still waits on me comes first. Then each flow: its rules, each with its test's result; its places, right, fixed or none; and what was fixed, said by what it does. `python3 .claude/tools/agenda.py closing GROUP` draws it again, any day, from my agenda's records.

Once `python3 .claude/tools/drive.py show SS` reads ended for every team, report it, then wait:

```
python3 .claude/tools/panes.py say --to MM --line "Session NN, my driver, reports that every team's drive ended: <what finished, and what stopped>."
```

Your thinker types "Session MM, my thinker, ends the drive." into your pane → mark it ended:

```
python3 .claude/tools/autonomous-drive.py end NN
```

It refuses while any session you drive still runs: close it by Step 3c, then end again.

Your last turn lists, under three labels: what waits on me, what finished, and what stopped. One line names your thinker: what it answered for me waits there, in its wave.

Each team's lead is closed by then, by Step 3c, but one I still speak to. Your move is the first thing waiting on me: a ruling of your own, or a session I still speak to. A ruling on your thinker's wave waits there: a Wait names it. Once nothing waits, your move is "Action: stop this session. Type `/9-session-stop`."

## Never

Never answer what your thinker's conversation does not hold.

Never rule for me how a flow behaves.

Never launch a team for my press that drives autonomously: fire it.

Never write a mission. Extra work is your thinker's to write, or my advisor's first message.
