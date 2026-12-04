---
name: team-stages
description: Plans the work in hand as missions, each with its number for life and the missions it needs, in stages A, B, C set by those needs.
allowed-tools: Read, Glob, Grep, Write, Skill
argument-hint: "[the work to plan] — omit for the work this session holds"
---

# Team Stages

## Step 1 — Know my number

Your number, NN, as `CLAUDE.md` defines it. Your folder is `.claude/state/sessions/NN/`.

No `stages.json` there, and NN does not end in 0 → I sit off a team lead's seat. `python3 .claude/tools/launch.py seat` prints the seat, SS. Run the skill `0-session-start` with `SS <my title's words>`: my folder and my pages move to SS. Say so in one line, and go on as SS.

My title's words are my name without its number: `07-search-thinking` gives `search thinking`.

## Step 2 — Take the work

An argument → it is the work.

None → the work this session holds with me: my rulings in chat, its research.

`.claude/state/sessions/NN/stages.json` exists → this session's own research adds only missions I ruled.

Read every file the work names. Never plan from memory.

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

- One item per proposed mission. It shows its name, what it builds, the parts it writes and calls, and where it came from: "session 12, wave 7, item 32".

Nothing new → say so in one line, and stop.

## Step 4 — Read the rules

Read `knowledge/0010-playbook/0011-teams/the-stages.md` and `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-sizing-a-stage.md`.

Read `knowledge/0010-playbook/0013-thinking/the-parts.md` and `knowledge/0010-playbook/0019-targeted/the-map/the-repository.md`, each when it exists.

## Step 5 — Cut the missions

A mission is one session's work, whole: one piece that unlocks others, never a whole feature. A feature may span several.

Cut by unlock. What most missions need is cut smallest, and sits in stage A, first.

A seam is what two missions agree before either builds: whose lines of a shared file are whose, each new name, each migration number. `team-mission` section 3 writes it into both. A seam mission goes first, in stage A, and builds that alone, in three cases only:

- A shared file is split before anyone builds.
- Both missions call something neither of them builds.
- More than two missions write the file.

Each mission that waited on that file then needs the seam mission, by result. A shape the earlier builder chooses is a real use: that wait stays.

Name the parts each one writes, as `knowledge/0010-playbook/0013-thinking/the-parts.md` names them.

Work whose want I have not stated gets a discovery mission first. It writes no part. Each mission of that work needs its result.

My want is stated when my words answer who, what, when, where and why. Discovery asks me each one they leave open.

I ask for discovery → it comes first, stated or not.

A mission building something I will look at, whose look I have not settled, gets a prototype mission. Its part is its subject. The mission needs its winner.

A mission's name reads whole, in five words at most, unique in the plan. It never ends on a joining word, like "and" or "the". Its session takes its first three words, so no two names share those.

- ❌ "callers and the"
- ✅ "search asks"

## Step 6 — Name each need, then place each mission

Follow `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-sizing-a-stage.md`, step by step. It applies the one test in `knowledge/0010-playbook/0011-teams/the-stages.md`.

Each mission names every mission it waits on, and why: the result it uses, or the function both rewrite. A shared file alone is never a wait.

Its needs set its stage. A mission needing nothing is in stage A. Any other sits one letter past the latest mission it names. A stage holds every mission its needs give, with no cap.

A mission joining mid-drive is placed the same way, even in a stage whose missions all stopped. A stage the session adding it names is never its place.

Stages keep the order the plan was written in. Never reorder one. A mission moves between stages through `python3 .claude/tools/needs.py place NN <id>`. Its id and its number stay, and nothing is renamed. `python3 .claude/tools/needs.py place NN`, with no id, moves every mission not launched to its letter.

Checks that wait alike fold into one mission, three at most. `python3 .claude/tools/needs.py folds NN` prints each fold: check missions naming the same missions, and waited on by the same ones. The fold keeps its first mission's id and number, and takes one step per flow. Each need naming a folded mission names that one. It keeps the numbers it took, as `"folded": [84, 90]`: none is ever handed out again, and the fold takes no fourth check.

Two small missions in line merge the same way, and `needs.py folds NN` prints each pair: the second waits on the first alone, nothing else waits on the first, and both run on medium effort. The first keeps its id and number, and takes the second's steps after its own. Missions that wait alike, as folded checks do, merge only when seats are short: merged, they run in turn.

A plan written with no number stays so, to its end. A mission joining it takes an id and no number. `.claude/lib/needs.py` keeps its cap of nine a stage, and `needs.py place` renumbers there.

## Step 7 — Write the plan

Write `.claude/state/sessions/NN/stages.json` with the Write tool.

```json
{"seams": [],
 "stages": [
  {"name": "Stage A", "missions": [
    {"id": "A1", "no": 1, "name": "vault and docs",
     "file": ".claude/state/sessions/NN/missions/A1-vault-and-docs.md",
     "model": "claude-opus-5-5", "effort": "medium"}]},
  {"name": "Stage B", "missions": [
    {"id": "B1", "no": 2, "name": "docs pages",
     "file": ".claude/state/sessions/NN/missions/B1-docs-pages.md",
     "model": "claude-opus-5-5", "effort": "medium",
     "needs": [{"on": "A1", "result": "the vault's new pages"}]}]}]}
```

A mission takes `id`, `no`, `name`, `file`, `model` and `effort`. Its model and effort are its row's in `knowledge/0010-playbook/0011-teams/the-models.md`. It names no account. The tool adds the rest.

`no` is its number for life: 1 upward in the order written, never handed out twice, even once its mission is gone. A mission joining later takes the next number never used. I read it as "mission 05", on my page and in your turns. Its `id` is written once, from the stage it first sits in, and never changes: a need's `on` and each command take it.

A mission past stage A also takes `needs`: one entry per mission it waits on, and per reason. Each names `on`, a mission of this plan, and exactly one of three beside it:

- `file`: the path both missions write, with `both` beside it, the function both rewrite: `{"on": "B1", "file": "<path>", "both": "the function `end`"}`.
- `result`: what of that mission's work it uses, a call or a test, in a few words.
- `word`: my order to hold it, naming no need, in my words. I tell you to hold a mission → this entry, on each mission it sits behind: `{"on": "C2", "word": "<my order, in my words>"}`.

Each need is a wait, as `.claude/skills/clarify-items/SKILL.md` Step 2's wait rule says. My order naming no need, like "B2 after B1", is a `word` need. My page shows it as "held by your word alone". It lifts on my word in chat, through `needs.py lift`. No order of mine → no `word` need.

Two missions writing their own lines of one file wait on nothing. The plan's top key `seams` holds their seam, one entry per shared file: `{"file": "<path>", "missions": ["B1", "B2"], "split": "B1: the End's routes. B2: the Change's."}`. A mission adding a migration takes `migration`, its number alone.

`file` is `missions/<id>-<name, dashed>.md` in my folder. It need not exist yet.

The file exists → read it first. Keep every mission already queued or launched, and its `finish` list, exactly as they are. A plan holding no `seams` key was written before seams: give it no `seams` key, and its `file` needs stay as written.

Then check the plan:

```
python3 .claude/tools/needs.py check NN
```

It refuses a mission past stage A naming no need, a mission in a stage its needs do not give, an entry naming none or two of `file`, `result` and `word`, and a plan naming a kind. In a plan holding `seams`, it refuses a `file` need naming no `both`, a seam naming a mission the plan lacks, and a migration number held twice. It refuses a number held twice or missing, a name past five words or ending on a joining word, and two names sharing their first three words. It prints each fault, one line each, and writes nothing. Fix each, then run it again, until it prints "Session NN's plan names every need."

Then read its longest chain, the missions that run one after another, in minutes, each counted by its effort:

```
python3 .claude/tools/needs.py chain NN
```

A cut that shortens it wins. Cut again, by Step 5, while one does.

Then put the plan on its launch page, a row for every mission of every stage. It keeps every row I changed:

```
python3 .claude/tools/schedule.py plan NN
```

A team's plan written in another session's folder, `.claude/state/sessions/MM/autonomous-drive/NN/`, runs both as `needs.py check NN --from MM` and `schedule.py plan NN --from MM`.

## Step 8 — Propose the finish list

`python3 .claude/tools/drive.py show NN` prints it. It holds lines → Step 9.

None → it is what is true once this team is done, one line each. A result I can check, never a step. Never a whole test script: `knowledge/0010-playbook/0015-coding/the-coding-axioms.md` axiom 8. A line's command runs a test file through its package's runner, as `knowledge/0010-playbook/0015-coding/coding-protocols/protocol-testing.md` step 9 says.

- ❌ "The search backend mission has stopped."
- ✅ "A member signs up on band 00, and the admin page shows it."

Its last line is "Implemented and verified.", unless my words stop the team earlier.

A team never ends on a walk with me. A walk with me joins a plan only when I ask for one.

My want is not stated yet → propose no lines. The discovery mission's objective is my agree on them.

## Step 9 — Say it

Lay the plan out in chat: one line per stage, its letter, then each mission's number and name, as "mission 05, search asks". A plan holding no number names each by its id.

Under each mission, one line per need: the mission it needs, then the result, or the function both rewrite. A hold reads "held by your word alone", my order's words beside it.

Then its longest chain, in missions and minutes, as `needs.py chain NN` prints it.

The page carries the same.

Then each proposed line of the finish list. My ruling on the plan rules them too.

## Never

Never leave a wait out of the plan. Each mission names every mission it waits on, as a need.

Never write a wait for a shared file alone.

Never give two missions one name.

Never change a mission's number or its id.

Never fold or merge a builder with its own check, nor fold work whose needs differ.
