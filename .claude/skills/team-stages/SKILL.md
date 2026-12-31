---
name: team-stages
description: Plans the work in hand as missions, each named by two letters for life, the first its stage's, with the missions it needs, in stages set by those needs.
allowed-tools: Read, Glob, Grep, Write, Skill
argument-hint: "[the work to plan] — omit for the work this session holds"
---

# Team Stages

## Step 1 — Know my number

No `stages.json` in `.claude/state/sessions/NN/`, and NN does not end in 0 → I sit off a team lead's seat. `python3 .claude/tools/launch.py seat` prints the seat, SS. Run the skill `0-session` with `SS <my title's words>`: my folder and my pages move to SS. Say so in one line, and go on as SS.

My title's words are my name without its number.

## Step 2 — Take the work

An argument → it is the work.

None → the work this session holds with me: my rulings in chat, its research.

`.claude/state/sessions/NN/stages.json` exists → this session's own research adds only missions I ruled.

## Step 3 — Propose what stopped missions surfaced

No `stages.json` → Step 4.

`python3 .claude/tools/plan-page.py states NN` prints each mission's state.

No mission reads stopped → Step 4.

`python3 .claude/tools/clarify-page.py answers NN` says `sent` → fold it through `clarify-items`. A new round opens → stop. Every item settled → the missions I agreed are the work. Go to Step 4.

Otherwise, read what each stopped mission surfaced:

- Its `.claude/state/sessions/NN/answers/<id>.md`.
- Its session's last turn: `python3 .claude/tools/transcript.py copy SS --into NN`, then only the copy's last session turn.
- Its kept report, `.claude/state/sessions/NN/reports/<id>/report.md`, when one exists.

New work I have not ruled → judge it against my goal. It fits → it is the work: go to Step 4. It does not → propose it through `clarify-items`, with the `then:` line I was given. Stop.

- One item per proposed mission. It shows its name, what it builds, the parts it writes and calls, and where it came from.

Nothing new → say so in one line, and stop.

## Step 4 — Read the rules

Read `knowledge/0010-playbook/0011-teams/the-stages.md`, `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-a-teams-stages.md`, `knowledge/0010-playbook/0011-teams/teams-protocols/mission-protocols/mission-protocols-MOC.md` and `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-sizing-a-stage.md`.

## Step 5 — Cut the missions

A stage that builds → one mission for each area, by `knowledge/0010-playbook/0011-teams/the-stages.md`, under "A stage that builds". It takes its rulings and finish lines, no step, no seam.

A stage that only reads, searches or tests → small pieces, one for each session, as many as its seats allow.

Each mission serves one mission protocol, or is one its index lists as taking none.

A seam is what such small missions agree before any starts: whose lines of a shared file are whose, and each new name. `team-mission` section 3 writes it into each. A shared file no seam names refuses its second writer. A piece they share, like one list of cases, is written whole in the seam's `split`, so none waits for it.

A file a command writes whole is no shared file: each mission runs its command again before its report.

Count each one's files by `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-sizing-a-stage.md` step 8.

Name the parts each one writes, as `knowledge/0010-playbook/0013-thinking/the-parts.md` names them.

A subject in parts → cut every ruled part's missions now, as `knowledge/0010-playbook/0011-teams/the-stages.md` rules under "A subject in parts".

What I say I think through myself is a thinking mission: `1-team` Step 9 writes it. It takes no tester.

Other work whose want I have not stated gets a discovery mission first. It writes no part. Each mission of that work needs its result.

My want is stated by `the-thinking-axioms.md`'s questions. Discovery asks each one left open.

I ask for discovery → it comes first, stated or not.

A mission building something I will look at, whose look I have not settled, gets a prototype mission. Its part is its subject. The mission needs its winner.

A mission's name reads whole, in five words at most, unique in the plan. It never ends on a joining word. Its session takes its first three words, so no two names share those.

- ❌ "callers and the"
- ✅ "search asks"

## Step 6 — Name each need, then place each mission

Follow `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-sizing-a-stage.md`, step by step. It applies the one test in `knowledge/0010-playbook/0011-teams/the-stages.md`.

Each mission names every mission it waits on, as `the-stages.md` rules.

Its needs set its stage, as `knowledge/0010-playbook/0011-teams/the-stages.md` rules. A stage the session adding a mission names is never its place.

Then give each Build and each Check its tester, as `protocol-a-teams-stages.md` rules: one mission on `protocol-a-final-check`. A mission added to a stage joins its tester's needs, until that tester launched. A screen check beside a Build joins the last tester's instead.

A mission moves between stages through `python3 .claude/tools/needs.py place NN <id>`. Its id stays, and nothing is renamed. `python3 .claude/tools/needs.py place NN`, with no id, moves every mission not launched to its stage.

`python3 .claude/tools/needs.py folds NN` prints each fold and each merge, by the sizing protocol's step 6. A fold keeps its first mission's id, and takes one step per flow. Each need naming a folded mission names that one. It keeps the pairs it took, as `"folded": ["AD", "AF"]`: none is ever handed out again. A merge's first mission keeps its id, and takes the second's steps after its own.

## Step 7 — Write the plan

Write `.claude/state/sessions/NN/stages.json` with the Write tool.

```json
{"seams": [],
 "stages": [
  {"name": "Stage 1", "missions": [
    {"id": "AA", "name": "member call",
     "file": ".claude/state/sessions/NN/missions/AA-member-call.md",
     "protocol": "protocol-a-server-mission",
     "model": "claude-opus-5-5", "effort": "medium", "files": 57,
     "checklist": true},
    {"id": "AB", "name": "stage 1 tester",
     "file": ".claude/state/sessions/NN/missions/AB-stage-1-tester.md",
     "protocol": "protocol-a-final-check",
     "model": "claude-opus-5-5", "effort": "medium", "files": 0,
     "needs": [{"on": "AA", "result": "its code, to test"}]}]}]}
```

A mission takes `id`, `name`, `file`, `protocol`, its mission protocol's file name, `model`, `effort` and `files`, the count of files it writes. Its model and effort are its row's in System's chart: `python3 .claude/tools/launch.py chart`. A tester takes the row of data code. It names no account. The tool adds the rest. A plan whose missions name no protocol gives none to a mission joining it.

A mission that builds an area adds `"checklist": true`: `needs.py check` refuses a builder without it.

My words "with Codex" give a mission to Codex → it takes `"ai": "codex-1"`, or `"codex"` for its account with most room, and no `model` nor `effort`. Who stands behind it: `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-an-outside-ai.md`, under "With Codex". Missions suiting Codex, unasked → name them in your turn.

`id` is its two letters for life. The first names its stage: A for stage 1, B for stage 2. The second follows `knowledge/0010-playbook/0011-teams/the-stages.md`, never handed out twice, even once its mission is gone. `python3 .claude/tools/needs.py pair NN <each id it needs>` prints it, with `--tester` for a tester. A mission moved keeps its id, first letter too. I read it as "mission AC", on my page and in your turns. A need's `on` and each command take it. A plan written before pairs keeps its ids, A1, and its numbers, `no`, until it ends: a mission joining it takes the next of each.

A mission past the first stage, or a tester, also takes `needs`: one entry per mission it waits on, and per reason. Each names `on`, a mission of this plan, and exactly one of four beside it:

- `file`: the path both missions write, with `both` beside it, the function both rewrite: `{"on": "AB", "file": "<path>", "both": "the function `end`"}`.
- `result`: what only its running code gives, a test it breaks or an output, in a few words.
- `ruling`: what I settle in that mission's session, still running, one of its objectives word for word. Only a thinking mission takes it: `1-team` Step 9. It lifts once that objective is marked.
- `word`: my order to hold it, naming no need, in my words. I tell you to hold a mission → this entry, on each mission it sits behind: `{"on": "AC", "word": "<my order, in my words>"}`.

Each need is a wait, as `.claude/skills/clarify-items/SKILL.md` Step 2's wait rule says. My order naming no need is a `word` need. It lifts by itself once its mission stops, checked. No order of mine → no `word` need. My order to wait for my word alone is a pause point: `python3 .claude/tools/drive.py point NN <id>`.

I lift it sooner in chat → `python3 .claude/tools/needs.py lift NN <id> <on>`, once per word it carries. It deletes each entry and places the mission. Rewrite its words through `team-mission`.

I tell you a mission no longer needs another → delete that entry, then `python3 .claude/tools/needs.py place NN <id>`.

Two missions that only read, search or test, each writing its own lines of one file, wait on nothing. The plan's top key `seams` holds their seam, one entry per shared file: `{"file": "<path>", "missions": ["AB", "AC"], "split": "AB: the End's cases. AC: the Change's."}`. A session outside the plan writing the file too → its number, under the seam's `sessions`. A mission adding a migration takes `migration`, its number alone.

A plan that builds nothing, its stage 1 short of nine, with missions waiting on it → the plan's top key `narrow` says what truly holds them, in one line.

A plan in parts takes the top key `parts`, one entry per part, in order: `{"part": 2, "name": "a member's photo", "builds": "the photo page", "needs": [1]}`. Ruled parts that touch enter as one part. A part still to rule takes `"ruled": false`, and no mission. Each mission takes `part`, its number.

`file` is `missions/<id>-<name, dashed>.md` in my folder. It need not exist yet.

The file exists → keep every mission already queued or launched, and its `finish` list, exactly as they are. A plan holding no `seams` key was written before seams: give it no `seams` key, and its `file` needs stay as written.

Then check the plan:

```
python3 .claude/tools/needs.py check NN
```

It prints each fault, one line each, and writes nothing. Fix each, then run it again, until it prints "Session NN's plan names every need."

Then read its longest chain, in minutes, and each stage's width:

```
python3 .claude/tools/needs.py chain NN
```

Cut a stage that only reads, searches or tests again, by Step 5, as the sizing protocol's step 7 rules.

Then put the plan on its launch page, a row for every mission of every stage:

```
python3 .claude/tools/schedule.py plan NN
```

A team's plan written in another session's folder, `.claude/state/sessions/MM/drive/NN/`, runs both as `needs.py check NN --from MM` and `schedule.py plan NN --from MM`.

## Step 8 — Propose the finish list

`python3 .claude/tools/drive.py show NN` prints it. It holds lines → Step 9.

None → it is what is true once this team is done, one line each. A line's command runs a test file through its package's runner, as `knowledge/0010-playbook/0015-coding/coding-protocols/protocol-testing.md` says.

- ❌ "The search backend mission has stopped."
- ✅ "A member signs up on band 00, and the admin page shows it."

Its last line is "Implemented and verified.", unless my words stop the team earlier.

My want is not stated yet → propose no lines. The discovery mission's objective is my agree on them.

## Step 9 — Say it

A plan in parts opens on its parts: `python3 .claude/tools/needs.py parts NN`, quoted.

Lay the plan out in chat: one line per mission, its pair and name, as "mission AC, search account", in the plan's order.

Under each mission, one line per need: the mission it needs, then the result, or the function both rewrite. A hold reads "held by your word", my order's words beside it, then when it lifts.

Then its longest chain and each stage's width, as `needs.py chain NN` prints them.

The page carries the same.

Then each proposed line of the finish list.

## Never

`knowledge/0010-playbook/0011-teams/the-stages.md` and the steps above hold each never.
