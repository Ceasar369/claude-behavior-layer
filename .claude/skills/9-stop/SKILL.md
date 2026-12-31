---
name: 9-stop
description: Stops this session once nothing I asked for holds it, or ends the sessions I name, their finished files saved first. "Stop a session" and "Kill sessions 3, 4 and 5" mean this skill.
allowed-tools: Read, Glob, Skill
argument-hint: "[now · NN NN … · NN … with MM … · dry NN … · NN keep <files>] — bare checks, then stops this session; now stops it at once; numbers end those sessions; with saves the resting sessions MM too, and they go on; dry only reads what the save meets; keep takes that session's files first, or all"
---

# 9 — Stop

`.claude/hooks/9-stop.py` does every stop itself.

`/9-stop now`, `/9-stop NN …` and your own Skill call never reach this body. Your own Skill call reaching it means the hook did not fire. Report that, and stop.

Every stop first commits the files holding its session's uncommitted lines, and no other: no session waits on another's commit. It reads those alone: secrets, style, names and lean. Publishing runs after it. A red one → the stop is refused, and names it. `now`, and a session with no Claude left, end anyway: the line says what stays unsaved.

`/9-stop NN NN …` saves them all in one commit, so idle sessions needing each other's files go together. A file a session at work still writes, or one red, refuses them all: nothing is saved, nobody ends. A stage's save, `with` and `dry`: `team-drive`'s `finishes.md`, under "Your own plan".

The hook's line says my stop is refused → fix what it names first, at once. Then go on below.

I typed the bare stop. Before it runs, you check one thing: does anything I asked for still hold it?

## Step 1 — Find what holds the stop

Only one thing holds it: work I asked for, still unfinished.

Each item quotes my words asking for it. No quote, no item.

## Step 2 — Nothing holds it

First end each pane the hook listed, launched to test or help, through `/9-stop NN`. It never holds the stop.

Call the Skill tool with `9-stop`. Write nothing more before it.

The stop ends your turn there. I see its line.

## Step 3 — Something holds it

Run `clarify-items`, one item per thing found. Then wait. Never stop.

## How a session ends

One session ends another through `/9-stop NN`, its finished files saved first: its transcript, and its report when one is written. One it drives closes as `successor.py close` closes it. Neither asks a report: one is written when I ask it, or another session uses it. Its folder then goes, with every file inside. A file another session still uses is taken first, in the same stop: `/9-stop NN keep briefs/ waves/`, or `/9-stop NN keep all`. It lands in your `reports/`, under its title. I named one, or a handover needs it → take it. Habit never is a reason.

| Case | It ends through |
|---|---|
| A mission, helper or builder, its finish proven by `mission-close.py`, its report filed with its launcher | `/9-stop`, by itself, at once, unasked |
| A session another launched or drives, its work judged: a trial, a test pane, a drawing replaced or locked in, any AI alike | `/9-stop NN`, by that one, at once, unasked. A round waiting for my pick stays, and one I opened or talk with |
| My words naming the session | `/9-stop NN` |
| A gone session, no Claude left | `/9-stop NN` |
| This session itself | `/9-stop` |

## Never

Never hold the stop on ports, servers, browser panes or background shells.

Never hold it on a file in your folder.

Never hold it on something I parked.

Never hold it on an idea, a proposal or a next step.

Never hold it on a step to verify or think first. This check is that step.
