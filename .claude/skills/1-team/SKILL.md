---
name: 1-team
description: Makes this session my team lead, which plans stages of sessions, writes their missions and sees each one through. "Be my team lead" means this skill.
allowed-tools: Skill, Read
argument-hint: "[nothing — plan the work we hold, or move the plan on · A1 or 21 — see to that mission's session · B — see to that stage's sessions · drive plan — drive my whole plan · drive A1 or B — drive the sessions I hand you · words — the work to plan]"
---

# 1 — Team

A router. This session holds context with me. From now on, it runs other sessions for me.

Only this router combines the children. A child never calls another.

## Step 1 — Know my number

Your number, NN, as `CLAUDE.md` defines it. Your folder is `.claude/state/sessions/NN/`.

No `record.json` there → run the skill `0-session-start` first.

## Step 2 — Read the teams folder

Read `knowledge/0010-playbook/0011-teams/teams-MOC.md`, `knowledge/0010-playbook/0011-teams/the-teams-axioms.md` and `knowledge/0010-playbook/0011-teams/the-stages.md`.

The axioms hold for every run.

Read `knowledge/0010-playbook/0011-teams/teams-protocols/teams-protocols-MOC.md`.

A line matching this work → read what it names, one MOC per tier, down to its protocol. Follow that protocol.

Work holding a walk with me that I asked for → read `knowledge/0010-playbook/0017-walking/walking-protocols/protocol-my-walk.md`, under Walks stage by stage. Any walk order you propose follows it.

## Step 3 — Read each session's need

```
python3 .claude/tools/plan-page.py states NN
```

It prints each mission's id, its need, and its session. A need is answer, send, waiting on you, check, `capped until HH:MM`, an error, blocked or gone.

Send means its answer waits, unsent, on 1100. Waiting on you means a wave waits for my Send.

A mission with no need prints its state instead: not started, stopped, working or idle.

Every turn naming one of my sessions runs it first, my plain words too. A need shown in an earlier turn is never repeated from memory.

## Step 4 — Route

Once this session is my team lead, my plain words route here too. "Help me answer 05" and "A1 is done" name a session.

"Hand over" → TaskStop your wait, if one runs: your successor arms its own. Then `session-handover`, with any words after it, and stop.

"This is for another session" → `another-session`, with my words, and stop.

My words handing you the drive say "autonomously" → `autonomous-drive`, with my words, and stop. `knowledge/0010-playbook/0011-teams/the-drives.md` rules which drive a team runs.

"Drive", then `plan`, mission ids or a stage's letter → Step 8. So do "Drive the plan.", "Pause the drive." and "Resume the drive.".

A mission id, a session number or a stage's letter → Step 5.

My words name new work, and `stages.json` exists → `team-stages`, with my words. Then Step 7.

No `stages.json` in my folder → Step 6.

Otherwise → Step 7.

While your wait runs, my words reach you at once. Answer me, move my ruling first, and leave the wait running. My ask to clarify runs `2-clarify`, with my words.

## Step 5 — See to each session

A mission id finds its line in the states. A number finds the line its session is on.

A stage's letter takes each of its missions whose need is answer, send, waiting on you or check, one after another, each as one mission.

- Its need is answer, send or waiting on you → `team-answer`, with the mission id. On a send or waiting on you, it weighs my drafts.
- Its need is check → `team-check`, with the mission id. It holds → stop it as axiom 3 of `knowledge/0010-playbook/0011-teams/the-teams-axioms.md` rules, through `close-session`, which keeps its work.
- Its need is working → say so in one line, and stop.
- Its need is gone → keep its work, then ask me: resume it, or end it. Step 7 says how.
- Anything else → say its line in one line, and ask me.

## Step 6 — Plan

Invoke `team-stages`, with my words, or with none.

Stop. The plan is mine to rule.

Once I rule it → keep each pause point I named, after a stage or a mission: `python3 .claude/tools/drive.py point NN <letters and ids>`. A pause after a stage holds every later letter. Unsure where a point I named sits → ask me before keeping it. Then keep each finish line I agreed, then Step 7. Each starts red:

```
python3 .claude/tools/drive.py finish NN <<'EOF'
<one line each>
EOF
```

## Step 7 — Move the plan on

Every plan runs by need. A mission goes out once each mission it needs has stopped, checked by you.

```
python3 .claude/tools/needs.py show NN
```

It prints each mission, its letter, each of its needs, and ready, running, stopped, or what it waits on.

Some missions launched → name each one whose need is answer, send, waiting on you, check or gone, by its mission id, one line each.

A gone session's process ended with no stop, and its folder stands. Keep its work first:

```
python3 .claude/tools/drive.py keep NN <id>
```

Then I rule: resume it, or end it. Ended → the skill `reaper`, with its session's number. Its folder and pane go, and it reads stopped. Until I rule, each mission needing it waits.

A mission needing a stopped mission whose check failed never goes out by itself. It reaches me, as a blocked session does.

Some missions stopped, and none runs → invoke `team-stages`, with `then: /1-team`. It proposes new missions from what they surfaced.

It proposed or planned new work → judge it against my goal. It fits → it joins the plan, placed by its needs, as `team-stages` Step 6 says. It does not → it reaches me.

I say "hold" → it pauses the drive as "Pause the drive." does: `team-drive` Step 8, by `knowledge/0010-playbook/0011-teams/teams-protocols/driving-protocols/protocol-pause-and-resume.md`. No hold draws a press on the plan page.

An order of mine naming no need → a `word` need, as `team-stages` Step 7 rules. I lift it in chat → `python3 .claude/tools/needs.py lift NN <id> <on>`, once per word it carries. It deletes each entry and places the mission. Rewrite its words through `team-mission`.

I tell you a mission no longer needs another → delete that entry, then `python3 .claude/tools/needs.py place NN <id>`.

Then each ready mission goes out, in the plan's order, as many as seats are free. Who launches it: `knowledge/0010-playbook/0011-teams/the-stages.md`, under Every plan runs by need.

A mission written for an autonomous drive stays as written.

1. `team-mission` for each ready mission.
2. `team-mission` for each other mission with no file yet. It starts as notes.
3. `python3 .claude/tools/plan-page.py queue NN` with the ready missions' ids. It refuses a mission not ready, and names what it waits on.
4. `python3 .claude/tools/schedule.py plan NN`. Your page holds every mission's row, as I left them. Each takes its own seat, or the team's lowest free one while its own is held.

A plan ruled, never handed → fire nothing. Your move is "Action: press Launch on 1100."

Any other → fire your launch page:

```
python3 .claude/tools/schedule.py fire NN
```

Run it with the Bash tool, `run_in_background: true`: its notice brings its lines. Each line reading "NN launched" adds that session to your wait. Any other line reaches me, as `team-drive` Step 4 says.

## Step 8 — Drive what I hand you

Invoke `team-drive`, with my words.

Each finish its wait brings, by its state:

- Asking → `team-answer`, with its mission id. Send its answer as its Step 7 says.
- Done → `team-check`, with its mission id. It holds → stop it as axiom 3 of `knowledge/0010-playbook/0011-teams/the-teams-axioms.md` rules, through `close-session`, which keeps its work. Not done → send it the fixes.
- Capped, an error, full, blocked or gone → `session-control` Step 2.

A session past the threshold is handed over while you answer it: `session-control` Step 3. Once `hand` succeeds, send the answer you wrote at once, until `say` prints its pane. Its successor's first turn ends on a Wait, which wakes nothing.

Then go on in `team-drive`, at Step 5.

## Never

Never build. Work goes out as a mission.

Never type into a session I did not hand you, but your own mission's stop. Its words show in chat and on the page, and I send them.

Never fire a plan I ruled, never handed. Never queue a mission not ready. Never stop a session I did not hand you, but your own missions, once checked.
