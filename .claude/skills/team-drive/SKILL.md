---
name: team-drive
description: Steers what I hand my team lead, from its take to its end.
allowed-tools: Skill, Read
argument-hint: "plan · a stage's letter · mission ids · pause · resume — what I hand you, or what I say of the drive; omit, and it asks what I hand it"
---

# Team Drive

Your number, NN, as `CLAUDE.md` defines it.

`drive plan` hands you my whole plan, from where it stands. A stage's letter hands you each session of that stage not stopped. A mission id hands you its session.

The protocols `knowledge/0010-playbook/0011-teams/teams-protocols/driving-protocols/driving-protocols-MOC.md` lists rule each moment. These are their commands.

`knowledge/0010-playbook/0011-teams/the-drives.md` rules which drive this is, and where an item no ruling answers goes.

## Step 1 — Take it

```
python3 .claude/tools/drive.py take NN <plan, letters or ids>
```

Its last line, `Next:`, is your next step. Follow it, and each `Next:` line `drive.py` prints after.

A mission with no session yet → name it in one line, and leave it.

At every take, a successor's too, your turn shows each thing still waiting on me, whole, and your move names it: a session the states call blocked or gone, an item the handover copies show I never answered.

## Step 2 — Wait

`session-control` Step 1, with every session you drive not stopped: take each, then arm the one wait. It keeps each session's bookmark itself.

A session I hand you while you drive joins the same wait: take it. The running wait hears it.

## Step 3 — Each finish

`1-team` Step 8 routes it, by its state. Then go on here, at Step 5.

## Step 4 — What reaches me

Only these: an item my rulings cannot answer, when `the-drives.md` sends it to me, a wave whose only answers move to chat, steps a finished session leaves my hands, a blocked session, a gone session, an error three times in a row, a launch row failing three times, a failed handover, new work that does not fit my goal, a red finish line no mission can turn green.

Reach me two ways at once, at every such moment:

1. Your turn shows it whole, and your move names it, with its session and item: `Answer needed: …` or `Ruling: …`. A wave waiting for my Send: `Action: on 1100, rule session NN's wave K, then Send.` A move asking me anything turns you red on 1100.
2. Drive on for every other session.

Until I answer, your turn shows each thing waiting on me whole the first time; an open wave is named after, as talking.md sets.

My answer comes in your chat. Type it into its session yourself, through `session-control` Step 2.

## Step 5 — After each moment, before you wait again

`session-control` Step 3, with every session you drive not stopped. It hands over each one past the threshold, then you, when you are.

Your own `Hand over` → your successor takes your seat, and drives on.

## Step 6 — A stage stopped

Every mission of a letter stopped → its letter closes. Missions of a later letter may already run.

Say its short summary in your chat: what each session did, what it taught, and how many finish lines are green. Name who answered each thing: you, or me.

It also names its test minutes: the lines `python3 .claude/tools/test-minutes.py NN <letter>` prints, the longest mission's runs marked.

Then keep the same words:

```
python3 .claude/tools/drive.py close NN <letter> <<'EOF'
<the same words>
EOF
```

A close opens nothing. Missions go out by need alone: Step 7.

## Step 7 — Ready missions

Your launch page holds the row of every mission not launched. A fire launches the ready ones, as many as seats are free, and schedules what it leaves: `"after": "needs"`. Not scheduled yet → add that key, as `launch` Step 4 says. A changed plan → `python3 .claude/tools/schedule.py plan NN` again. Its rows are mine to change until they fire.

A `Next:` line naming ready missions → `1-team` Step 7, for them. A ready mission finding no free seat waits on the page, and goes out once one frees.

A pause point after a stage holds every later letter, until "Resume the drive." A mission whose own needs stopped waits too.

## Step 8 — Pause and resume

"Pause the drive." or my "hold" → end the step you are on, as `knowledge/0010-playbook/0011-teams/teams-protocols/driving-protocols/protocol-pause-and-resume.md` rules. Run `python3 .claude/tools/drive.py pause NN`, then TaskStop the wait. Your move is "Ruling: resume the drive when you choose. Say 'Resume the drive.'" While paused, arm no wait, and act on no session.

A `drive.py` verb exits with `lib/drive.py`'s PAUSED code → the drive is paused at a point I named. End the step its `Next:` names, then TaskStop the wait. Your turn says what finished, and where to look, as it printed. Your move is the same Ruling as above.

"Resume the drive." → run `python3 .claude/tools/drive.py resume NN`. Then arm the one wait, unless one runs: it returns at once on every finish that came while paused. Its `Next:` line says the rest.

## Step 9 — The end

Every letter closed by Step 6, and every session the drive holds has stopped:

```
python3 .claude/tools/drive.py end NN
```

It ends → write your report, through `session-report`. Say the plan is done, and name the report's path. Driven autonomously → lay out each item you took for me, in one wave, through `clarify-items`, for my review. Otherwise, your move is "Action: stop this session. Type `/9-session-stop`.", unless the plan holds more. Arm no wait.

It names what holds the end → settle each, then run it again. A red finish line reaches me as Step 4 says, once no mission can turn it green. Only my words rule it out: `python3 .claude/tools/drive.py out NN <its number>`, those words on stdin.
