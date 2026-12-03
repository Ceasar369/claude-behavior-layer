---
name: team-stages
description: Plans the work in hand as missions, each naming the missions it needs, in stages A, B, C set by those needs.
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

A mission is one session's work, whole.

Name the parts each one writes, as `knowledge/0010-playbook/0013-thinking/the-parts.md` names them.

Work whose want I have not stated gets a discovery mission first. It writes no part. Each mission of that work needs its result.

My want is stated when my words answer who, what, when, where and why. Discovery asks me each one they leave open.

I ask for discovery → it comes first, stated or not.

A mission building something I will look at, whose look I have not settled, gets a prototype mission. Its part is its subject. The mission needs its winner.

A mission's name is one to three words, unique in the plan. Its session takes that name.

## Step 6 — Name each need, then place each mission

Follow `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-sizing-a-stage.md`, step by step. It applies the one test in `knowledge/0010-playbook/0011-teams/the-stages.md`.

Each mission names every mission it waits on, and why: the file both write, or the result it uses.

Its needs set its stage. A mission needing nothing is in stage A. Any other sits one letter past the latest mission it names. A stage holds missions up to `.claude/lib/needs.py`'s cap: one past it takes the next letter with room, its needs unchanged. A mission joining a stage takes its lowest free number there: A2 after A1.

A mission joining mid-drive is placed the same way. A letter whose missions all stopped takes no new mission: it takes the first letter not stopped, at or past the one its needs give. A stage the session adding it names is never its place.

Stages keep the order the plan was written in. Never reorder one. A mission moves between stages through `python3 .claude/tools/needs.py place NN <id>`, which renumbers it and each need naming it.

## Step 7 — Write the plan

Write `.claude/state/sessions/NN/stages.json` with the Write tool.

```json
{"stages": [
  {"name": "Stage A", "missions": [
    {"id": "A1", "name": "vault and docs",
     "file": ".claude/state/sessions/NN/missions/A1-vault-and-docs.md",
     "model": "claude-opus-5-5", "effort": "medium"}]},
  {"name": "Stage B", "missions": [
    {"id": "B1", "name": "docs pages",
     "file": ".claude/state/sessions/NN/missions/B1-docs-pages.md",
     "model": "claude-opus-5-5", "effort": "medium",
     "needs": [{"on": "A1", "result": "the vault's new pages"}]}]}]}
```

A mission takes `id`, `name`, `file`, `model` and `effort`. Its model and effort are its row's in `knowledge/0010-playbook/0011-teams/the-models.md`. It names no account. The tool adds the rest.

A mission past stage A also takes `needs`, unless the stages before it are full: one entry per mission it waits on, and per reason. Each names `on`, a mission of this plan, and exactly one of three beside it:

- `file`: the path both missions write.
- `result`: what of that mission's work it uses, in a few words.
- `word`: my order to hold it, naming no need, in my words. I tell you to hold a mission → this entry, on each mission it sits behind: `{"on": "C2", "word": "<my order, in my words>"}`.

Each need is a wait, as `.claude/skills/clarify-items/SKILL.md` Step 2's wait rule says. My order naming no need, like "B2 after B1", is a `word` need. My page shows it as "held by your word alone". It lifts on my word in chat, through `needs.py lift`. No order of mine → no `word` need.

`file` is `missions/<id>-<name, dashed>.md` in my folder. It need not exist yet.

The file exists → read it first. Keep every mission already queued or launched, and its `finish` list, exactly as they are.

Then check the plan:

```
python3 .claude/tools/needs.py check NN
```

It refuses a mission past stage A naming no need while an earlier stage has room, a mission in a stage its needs and the cap do not give, an entry naming none or two of `file`, `result` and `word`, and a plan naming a kind. It prints each fault, one line each, and writes nothing. Fix each, then run it again, until it prints "Session NN's plan names every need."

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

Lay the plan out in chat: one line per stage, its letter, then each mission's id and name.

Under each mission, one line per need: the mission it needs, then the file or the result. A hold reads "held by your word alone", my order's words beside it.

The page carries the same.

Then each proposed line of the finish list. My ruling on the plan rules them too.

## Never

Never leave a wait out of the plan. Each mission names every mission it waits on, as a need.

Never give two missions one name.
