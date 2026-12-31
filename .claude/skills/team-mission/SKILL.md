---
name: team-mission
description: Writes the one file a launched session reads first, its mission, from my rulings file. Run by the writer session a plan's session launches, or by a team lead for one thinking mission.
allowed-tools: Read, Glob, Grep, Write, Edit
argument-hint: "PP A1 — the plan's session, then the mission to write; PP alone writes each mission its plan can write now"
---

# Team Mission

One writer session drafts every mission of a plan. The plan's session launches it: `1-team` Step 7, or a thinker planning teams. A lone thinking mission, its lead writes with this skill: `1-team` Step 9.

## Step 1 — Take the mission

The plan's session is PP. Its folder is `.claude/state/sessions/PP/`.

The id finds its entry in `.claude/state/sessions/PP/stages.json`: its name, its stage, its `file`, its needs. No id → each mission `python3 .claude/tools/needs.py write PP` names, stage by stage, in the plan's order.

A mission whose `file` exists already is left as it is.

## Step 2 — Ground it

Read `.claude/state/sessions/PP/rulings.md` whole, once: my rulings, as the plan's session wrote them. A ruling it lacks is never invented: the mission names what it waits on, and you say so in your report.

## Step 3 — Write the mission

Write its `file`. These sections, in order:

1. `# <id> — <name>`, then one paragraph: what you build, and who starts with you. The paragraph opens "You are mission AC.", its pair, or "You are mission 05.", its `no`, in a plan written before pairs: every turn and report names it so. One its own stage's tester needs adds: "Mission <the tester's id> tests your work."
2. `## Read first, whole` — `CLAUDE.md`, `knowledge/MOC.md` and `knowledge/0010-playbook/0011-teams/the-mission-rules.md`, then every ruling and file this work stands on. A mission building from a locked-in prototype names its winner's file. A mission that codes ends it with: "Then run `/5-coder`, before you write any code." A mission whose entry holds a `protocol` names that file, beside `knowledge/0010-playbook/0011-teams/teams-protocols/mission-protocols/mission-protocols-MOC.md`, and retells none of it. A mission building a group of my flows names "A group's build" in `.claude/skills/team-drive/SKILL.md`, and carries each flow's rules and places.
3. `## Your folder` — the parts you write. Nothing else is yours.
   - A mission building a ruled or locked look lists each page file it edits, `.tsx`, `.css` or `.mdx`, by its file name. A look I never settled → no page listed: it starts from a prototype.
   - A mission's agent runs no test: its session does, once it checked the work.
   - A mission holding known parallel work names `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-swarming.md` in its reads.
   - A prototype mission's folder holds its subject, and its subject's own rules: The Screen in `knowledge/0010-playbook/0015-coding/the-stack/the-screen/`, or for 1100 the page rules atop `.claude/lib/page.py`.
   - A helper session starts only while the plan's sessions running at once, its missions and their helpers, stay within its team's seats, as `.claude/lib/launch.py` gives them.
   - A mission the plan's `seams` names, one that only reads, searches or tests, takes one seam paragraph, the same in each mission it names: the shared file and the other missions; your lines, theirs, and each new name; a piece the plan settled, whole, as its `split` writes it. Then its closing line: "A red in the other mission's tests is named, never mended."
   - A mission its entry gives a `migration` names it: "Your migration number is <N>."
   - A mission sharing a file a command writes whole adds: "Run its command again right before you close."
4. `## Your ports` — your derived ports, from `knowledge/0010-playbook/0019-targeted/the-map/running-locally.md`.
5. `## The work, in order` — one `###` per step. Each names its edge cases, each with its answer, and ends with its check.
   - A step that removes or ends something ends with two checks, one for the act and one for its reason, each naming where its proof was read.
   - It never restates what `5-coder`'s path holds: a gate, a walk, band 00, a trap.
   - A prototype mission's work is one step: run `/4-prototype` with what it prototypes.
   - A mission folding several checks, as `team-stages` Step 6 folds them, takes one `###` step per flow it checks, each proved by its flow's walk test.
   - A mission merging two in line takes the second's steps after its own.
   - A mission its entry marks `checklist` builds one whole area. It takes no step: this section holds its rulings, word for word, and its area's files. Its session cuts them into lines itself.
6. `## Objectives` — these words, its objectives file's path filled in: "Your objectives are in `<path>`. Mark them as `the-mission-rules.md` rules, under Objectives." A `checklist` mission's adds: "They are your checklist. Run `/coder-checklist`, and add your own lines under them."
7. `## Report` — "When every objective is marked, and your tester, if you have one, says you are green, write your findings for me, if any, one line each, in `findings.md`, beside your record. Then run `python3 .claude/tools/mission-close.py <your session's number>`, in the background: it writes your report. Every line holds → call `9-stop`, with no word of mine. A red line → fix it, then run it again. A line it leaves to my lead → end your turn as it says." Steps left to my hands, or findings another mission needs read → its lead stops it, on these words alone: "When every objective is marked, say each, one line each, then end on a Wait naming my lead."
8. `## Rules you keep` — its closing rules, by its drive. Every mission's open with: "Fast matters, as `the-mission-rules.md` rules." Where they name the marks in its objectives file, a `checklist` mission's name its own lines there too.
   - A lead I handed the drive → technical choices are yours; one that changes what a person sees comes to me first. Talk to me through `/2-clarify`. Never write outside your folder, but the marks in your objectives file, and each failing run kept beside it. Never commit. Another session's change outside your folder is ignored, never repaired. When I say you are done, run `/9-stop`.
   - A drive over teams, extra work included → technical choices are yours. Session <its number>, my <driver, or team's lead>, drives you: your questions and your finish go to it, never to me. Ask your question, then stay idle: it answers in your pane. Only a prototype's picks and a ruling on how a flow behaves reach me. Never write outside your folder, but the marks in your objectives file, and each failing run kept beside it. Never commit. Another session's change outside your folder is ignored, never repaired. A mission you cannot close yourself ends on a Wait naming session <its number>. Stay idle: it checks your work, then runs `9-stop` on you. That session not launched yet, as when a thinker writes a waiting team's missions → it carries no number: "My <driver, or team's lead> drives you: the session that launched you, its seat under `launched_by` in your own `record.json`.", and its Wait names that session.

**A thinking mission** is written, its objectives too, by `knowledge/0010-playbook/0011-teams/teams-protocols/mission-protocols/protocol-a-thinking-mission.md`, under "How it is written". Where Steps 3 and 3b differ, it wins.

## Step 3b — Write its objectives

Write `missions/<id>-objectives.md`, beside its `file`.

```
# <id> — <name> · objectives

- [ ] <an end state>
  Serves: <my ruling, by its wave and item, or my words> · <N> minutes
  Run: `<command>` → <what it prints when the line holds>

- [ ] <an end state>
  Serves: <the same>
  Yours: <what I judge, and where I see it>
```

One `- [ ]` line per end state the whole mission reaches. A mission of a drive over teams takes Run alone.

A `checklist` mission takes its area's finish lines alone, never a step: its session writes the rest, and no line of either is a reason to cut the mission.

Each is SMART. Check each before you hand it back, and rewrite one that fails:

- Specific: one end state.
- Measurable: one proof under it, Run or Yours.
- Achievable: nothing outside the mission blocks it, no step contradicts it, and its command can pass on a calm Mac, with the code and the sandbox as they are.
- Relevant: `Serves:` names the ruling it serves.
- Time-bound: `Serves:` ends on its minutes, an estimate. At double, the lead acts, but on a `checklist` mission: there they forecast, and cut nothing.

A mission folding several checks holds every flow's lines, each flow's under its own `## <flow's name>` heading. One flow red never unmarks another's lines.

A finish line that one mission alone turns green joins that mission's objectives, as its last objective. Read the finish list first: `python3 .claude/tools/drive.py show PP`.

**Run** — a terminal command its session runs on this Mac, and what it prints when the line holds. It reads or tests, never writes. What it prints proves the whole claim. A build is the work's step, never a Run command: its Run line reads what the build left. It never runs a whole test script: it names the test files the mission changes. Each runs through its package's runner, as `knowledge/0010-playbook/0015-coding/coding-protocols/protocol-testing.md` says.

A mission on a protocol takes the lines of its "What you prove", and no others. A tester's name each test file, part and steps file its builders' missions name, then, at the team's end, each ruling marked.

A check mission changes no test file: its objectives name each test file that proves its flow, and it runs them itself, never passing a flow on a line it read.

A Run line proves on demand. A check on a condition sets that condition itself and never waits for it. A Run line never reads a file a later step deletes: a prototype's reads `python3 .claude/tools/prototype.py status`, since a lock deletes every other generation.

A mission names a new test file only with a reason `knowledge/0010-playbook/0015-coding/coding-protocols/protocol-testing.md` lists.

A mission naming a new test file takes one more objective per file: its failing run, kept before the code exists. Its session saves that run, with `--test-reporter=tap`, as `missions/<id>-red-<the test file's name>.txt`. Its Run line counts it: `grep -c "^ *not ok" <that file>` → `1` or more.

**Yours** — what only I can judge, because no command shows it: what a person sees, what a word means, which hit may stand. A prototype mission's is the winner I locked in. Thinking work's is my agree on its wave.

## Step 4 — Write it as me

`.claude/moments/writing.md` rules the voice, under "Writing for another reader".

A session not launched yet is named by its mission's id, its name or its purpose, never its number, as `session-launch` says under "Every message".

## Step 5 — Hand each stage back

A stage written → list each file, each ruling a mission found missing, and each mission changed from its plan entry or its finish lines, with what changed it, one line each, then end your turn. Its lead launches it, and tells you to go on: write the next stage. A mission launched already is never rewritten. The last stage handed back → stay idle: the plan's session sends back any that fails.

## Never

`.claude/moments/thinking.md`, under "Truth", holds the never: a ruling is never invented.

Never do the work itself.
