---
name: 1-team
description: Makes this session my team lead, which plans stages of sessions, writes their missions and sees each one through. "Be my team lead" means this skill.
allowed-tools: Skill, Read
argument-hint: "[nothing — plan the work we hold, or move the plan on · A1 or 21 — see to that mission's session · B — see to that stage's sessions · drive plan — drive my whole plan · drive A1 or B — drive the sessions I hand you · ruled BA — a ruling that mission waits on was made · words — the work to plan, or what I think through next]"
---

# 1 — Team

A router. This session holds context with me.

Only this router combines the children. A child never calls another.

## Step 1 — Know my number

No `record.json` in `.claude/state/sessions/NN/` → run the skill `0-session` first.

## Step 2 — Read the teams folder

Read `knowledge/0010-playbook/0011-teams/teams-MOC.md`, `knowledge/0010-playbook/0011-teams/the-teams-axioms.md` and `knowledge/0010-playbook/0011-teams/the-stages.md`.

## Step 3 — Read each session's need

```
python3 .claude/tools/plan-page.py states NN
```

It prints each mission's id, its need, and its session. A need is answer, send, waiting on you, check, `capped until HH:MM`, an error, blocked or gone.

Send means its answer waits, unsent, on 1100. Waiting on you means a wave waits for my Send.

A mission with no need prints its state instead: not started, stopped, working or idle.

## Step 4 — Route

Once this session is my team lead, my plain words route here too.

"Hand over" → `session-handover`, with any words after it, and stop.

"This is for another session" → `session-new`, with my words, and stop.

"Drive", then `plan`, mission ids or a stage → Step 8. So do "Drive the plan.", "Pause the drive." and "Resume the drive.".

`ruled`, then mission ids → Step 10.

A mission id, a session number or a stage → Step 5.

My order holding a mission, my lift of it, or a need I drop → `team-stages` Step 7.

My words name what I think through next → Step 9, plan or none.

My words name new work, and `stages.json` exists → `team-stages`, with my words. Then Step 7.

No `stages.json` in my folder → Step 6.

Otherwise → Step 7.

While your wait runs, my words reach you at once. My ask to clarify runs `2-clarify`, with my words.

## Step 5 — See to each session

A mission id, or a session's number, finds its line in the states.

A stage takes each of its missions whose need is answer, send, waiting on you or check, one after another, each as one mission.

- Its need is answer, send or waiting on you → `team-answer`, with the mission id. On a send or waiting on you, it weighs my drafts.
- Its need is check → `team-check`, with the mission id. It holds → stop it as axiom 3 of `knowledge/0010-playbook/0011-teams/the-teams-axioms.md` rules, through `9-stop`. It answers that a flow leaves its fold → join that flow to the plan, through `team-stages`.
- Its need is working → say so, and stop.
- Its need is with you → it is mine. Say so, and stop.
- Its need is gone → Step 7 says how.

## Step 6 — Plan

Invoke `team-stages`, with my words, or with none.

Stop. The plan is mine to rule.

Once I rule it → keep each pause point I named, after a stage or a mission: `python3 .claude/tools/drive.py point NN <stages and ids>`. A pause after a stage holds every later stage. Then keep each finish line I agreed, then Step 7. Each starts red:

```
python3 .claude/tools/drive.py finish NN <<'EOF'
<one line each>
EOF
```

## Step 7 — Move the plan on

`knowledge/0010-playbook/0011-teams/teams-protocols/protocol-a-mission-goes-out.md` rules a mission going out, and `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-closing-a-stage.md` a stage's close.

A mission goes out as `knowledge/0010-playbook/0011-teams/the-stages.md` rules, under Every plan runs by need.

```
python3 .claude/tools/needs.py show NN
```

It prints each mission, its stage, each of its needs, and ready, running, stopped, or what it waits on.

Some missions launched → name each one whose need is answer, send, waiting on you, check or gone, by its mission id, one line each.

A gone session's process ended with no stop, and its folder stands. Keep its work first:

```
python3 .claude/tools/drive.py keep NN <id>
```

Then I rule: resume it, or end it. Ended → the skill `9-stop`, with its session's number. Its folder and pane go, and it reads stopped. Until I rule, each mission needing it waits.

A part is still to rule, and the last stage written now builds → ask me that part, through `clarify-items`, without waiting for the stage's end.

Some missions stopped, and none runs → invoke `team-stages`, with `then: /1-team`. It proposes new missions from what they surfaced.

It proposed or planned new work → judge it against my goal. It fits → it joins the plan, placed by its needs, as `team-stages` Step 6 says. It does not → it reaches me.

I say "hold" → it pauses the drive as "Pause the drive." does: `team-drive` Step 7, by `knowledge/0010-playbook/0011-teams/teams-protocols/driving-protocols/protocol-taking-the-drive.md`. No hold draws a press on the plan page.

Then each ready mission goes out, in the plan's order, as many as seats are free. Who launches it: `knowledge/0010-playbook/0011-teams/the-stages.md`, under Every plan runs by need.

A mission written for a drive over teams stays as written.

1. `python3 .claude/tools/needs.py write NN` names missions to write → write `.claude/state/sessions/NN/rulings.md`: every ruling of mine the plan stands on, in my words, one a line. Then launch one writer for them all: `python3 .claude/tools/launch.py session --name "NN mission writer" --work "Writing missions" --for help --message "Run /team-mission NN. It drafts each mission python3 .claude/tools/needs.py write NN names, stage by stage, from my rulings in .claude/state/sessions/NN/rulings.md. Done when: each has its file and its objectives file · <N> minutes. List each stage's as you finish it."`. Keep its name: it seats the writer outside your nine. Go on below with what is ready.

   The plan's first writer → its start question, in the same turn: `knowledge/0010-playbook/0011-teams/the-stages.md`, under "An agreed plan starts by itself", names its asker. You → ask it now. Another, MM → end your turn on "Wait: my writer finishes stage 1 near HH:MM. Session MM asks you our start." MM does not follow you → type that ask to it too, through `session-message`.

   It lists a stage → first type "Go on with the next stage." into it, through `panes.py say`. Then read that stage's missions against the rulings file, and mend what is wrong. An objective failing `team-mission` Step 3b goes back to it, its letter named. A mission changed from what I agreed reaches me first, through `clarify-items`, as `knowledge/0010-playbook/0011-teams/the-stages.md` rules under "A subject in parts". All hold → steps 2 to 4 send that stage out, while it writes the next. Every stage written, each holding → `/9-stop` it.
2. A ready mission an earlier mission's finish changed → revise it yourself: `team-mission NN <id>`.
3. `python3 .claude/tools/plan-page.py queue NN` with the ready missions' ids. It refuses a mission not ready, and names what it waits on.
4. `python3 .claude/tools/schedule.py plan NN`. Each takes its own seat, or the team's lowest free one while its own is held.

The plan's first fire → read its start question first: `python3 .claude/tools/clarify-page.py answers MM`, MM its asker, then `python3 .claude/tools/transcript.py new MM` for my answer in chat.

- It stands nowhere → ask it yourself now, then read it the same way.
- I said yes, or said nothing, and the question waits for no answer → `python3 .claude/tools/drive.py take NN plan`, then fire.
- I said not now, or the question waits for my answer → fire nothing. Your move is "Ruling: our team starts on your yes."

Any later fire asks nothing. Fire your launch page:

```
python3 .claude/tools/schedule.py fire NN
```

Run it with the Bash tool, `run_in_background: true`: its notice brings its lines. Each line reading "NN launched" adds that session to your wait, a thinking mission's for its stop alone. Any other line reaches me, as `team-drive` Step 3 says.

## Step 8 — Drive what I hand you

Invoke `team-drive`, with my words.

Each finish its wait brings, by its state:

- Asking → `team-answer`, with its mission id. Send its answer as its Step 7 says.
- A thinking mission, stopped → no check. No `answers/<id>.md` in your folder → write it: `# Holds: you ended it`, then each ruling its objectives file marks, one line each. Then Step 7.
- Stopped by itself → Step 7 first, then `team-check`, with its mission id.
- Done → `team-check`, with its mission id. It holds → stop it as axiom 3 of `knowledge/0010-playbook/0011-teams/the-teams-axioms.md` rules, through `9-stop`. Not done → send it the fixes.
- Capped, an error, full, blocked or gone → `team-drive` Step 4.

A session past the threshold is handed over while you answer it: `team-drive` Step 6. Once `hand` succeeds, send the answer you wrote at once, until `say` prints its pane. Its successor's first turn ends on a Wait, which wakes nothing.

Then go on in `team-drive`, at Step 6.

## Step 9 — My next thinking

`knowledge/0010-playbook/0011-teams/the-stages.md` rules it, under "My next thinking".

1. Read what I ruled in each session of your plan my words touch: `python3 .claude/tools/clarify-page.py answers MM --since 1`, then `python3 .claude/tools/transcript.py new MM`. Read only.
2. My words leave open what the session settles, or what it waits on → ask me that alone, through `2-clarify`, and stop. What I settle there is never unclear: it is its objective.
3. Add its entry to your `stages.json`, every other entry kept as it is. It goes in the first stage: item 5 moves it to its own. No plan yet → `{"seams": [], "stages": [{"name": "Stage 1", "missions": [<its entry>]}]}`. `python3 .claude/tools/needs.py pair NN <each id it waits on>` prints its id. Its name takes five words at most, its first three shared with no other.

   ```json
   {"id": "BA", "name": "search", "file": ".claude/state/sessions/NN/missions/BA-search.md",
    "protocol": "protocol-a-thinking-mission", "model": "<its row's>", "effort": "<its row's>", "files": 0,
    "needs": [{"on": "AA", "ruling": "<the ruling, as AA's objectives file words it>"}]}
   ```

   Its row in `launch.py chart` is "Thinking with me". It can start now → no `needs`. AA holds no objectives file → name the ruling in my words.
4. Write my words for it, and each ruling it stands on, in `.claude/state/sessions/NN/rulings.md`, under its id. One mission → write it yourself: `team-mission NN <id>`. Several → one writer, as Step 7's first item launches it, and go on once it hands them back.
5. `python3 .claude/tools/needs.py place NN <id>`, then `python3 .claude/tools/needs.py check NN`, then `python3 .claude/tools/schedule.py plan NN`.
6. It waits on a ruling → say which, in which session, and stop. 1100 types `/1-team ruled <id> in session MM` once I made it.
7. Else launch it at once: `python3 .claude/tools/plan-page.py queue NN <id>`, then `python3 .claude/tools/schedule.py fire NN`, in the background.

Say which session opened, and its objectives. Your move names no wait on it.

## Step 10 — A ruling was made

1100 typed it. For each mission it names, read that ruling: its objective's `Shown:` line, or, with no objectives file, `python3 .claude/tools/clarify-page.py answers MM`.

- It is made → add it to `rulings.md`, write it into its mission file, quoted, in place of the wait, then Step 9's item 7. No objectives file → first `python3 .claude/tools/needs.py lift NN <id> <the id it waits on>`.
- It is not → say so in one line, and stop.

I tell you in chat that I ruled it → the same.

## Never

`knowledge/0010-playbook/0011-teams/the-teams-axioms.md` holds each never.
