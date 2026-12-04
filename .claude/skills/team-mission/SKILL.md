---
name: team-mission
description: Writes the one file a launched session reads first, its mission, from my rulings.
allowed-tools: Read, Glob, Grep, Write, Edit
argument-hint: "A1 — the mission to write; one not ready, nor about to be, gets its notes; omit, and it asks which mission"
---

# Team Mission

## Step 1 — Take the mission

Your number, NN, as `CLAUDE.md` defines it. Your folder is `.claude/state/sessions/NN/`.

The id finds its entry in `.claude/state/sessions/NN/stages.json`: its name, its stage, its `file`, its needs.

It is ready, or about to be, or an autonomous drive is being prepared → Step 2.

Otherwise → Step 5.

## Step 2 — Ground it

Read every ruling it carries: my rulings in chat. Read its notes too: each is what a session taught, a claim, never my ruling.

Read every file it will name. Never state a fact from memory.

## Step 3 — Write the mission

Write its `file` with the Write tool. These sections, in order:

1. `# <id> — <name>`, then one paragraph: what you build, and who starts with you. In a plan holding numbers, the paragraph opens "You are mission 05.", its `no`: every turn and report names it so.
2. `## Read first, whole` — `CLAUDE.md`, `knowledge/MOC.md`, `.claude/rules/talking.md` and `.claude/rules/thinking.md`, then every ruling and file this work stands on. A mission building from a locked-in prototype names its winner's file. A mission that codes ends it with: "Then run `/5-coder`, before you write any code." A walk mission names `knowledge/0010-playbook/0015-coding/coding-protocols/protocol-walk-and-close.md`. A mission building a group of my flows names "A group's build" in `.claude/skills/driver/SKILL.md`, and carries each flow's rules and places.
3. `## Your folder` — the parts you write. Nothing else is yours. A mission whose work spans two parts that never share a file may grant one of them to a helper, in one more line: "A helper may take <part>, through `helper-session`." A mission holding known parallel work grants one line per piece, and names `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-swarming.md` in its reads. A walk mission's folder holds its record, and grants its helper: "A helper may take the parts your walk's build lines need, through `helper-session`." A prototype mission's folder holds its subject, and its subject's own rules: The Screen in `knowledge/0010-playbook/0015-coding/the-stack/the-screen/` when it exists, or the page rules atop `.claude/lib/page.py`. A helper is granted only while the plan's sessions running at once, its missions and their helpers, stay within its team's seats, as `.claude/lib/launch.py` gives them. A mission the plan's `seams` names takes one seam paragraph, the same in both missions: the shared file and the other mission; your lines, its lines, and each new name; your migration number, the plan's. Then its closing lines: "Run that file's test files last. A file a command writes whole is written again right before your report. A red in the other mission's tests is named, never mended. Tell my lead once your code is in, then stay idle: its word starts your last run, once the other's code is in too."
4. `## Your ports` — your derived ports, from `knowledge/0010-playbook/0019-targeted/the-map/running-locally.md` when it exists.
5. `## The work, in order` — one `###` per step. Each names its edge cases, each with its answer, and ends with its check. A step that removes or ends something ends with two checks, one for the act and one for its reason, each naming where its proof was read. It never restates what `5-coder`'s path holds: a gate, a walk, band 00, a trap. A walk mission's work never restates its protocol. A prototype mission's work is one step: run `/4-prototype` with what it prototypes. A mission folding several checks, as `team-stages` Step 6 folds them, takes one `###` step per flow it checks, and writes each flow's built lines in that flow's own file. A mission merging two in line takes the second's steps after its own.
6. `## Objectives` — these words, its objectives file's path filled in: "Your objectives are in `<path>`. Read them before you start. A `Run:` line is yours to prove: run its command. It prints what the line says → turn its `- [ ]` into `- [x]`, and add a `Shown:` line under it, quoting its output. Nothing it did not print. It prints anything else → go back to the work, then run it again. A Run line never needs my judgment: its command decides. A `Yours:` line is mine. One waiting on my lock-in is marked by my line `— I lock it in; this is my lock-in`, through `objectives.py`, never a wave. Once every Run line is marked, bring me every other Yours line together, in one `/2-clarify` wave, then wait. My agree marks it: `- [x]`, and a `Shown:` line naming its wave and item. My feedback asks a proof instead → prove it, then mark it, its `Shown:` naming the wave, the item and that proof. Change only a line's mark, never its words. `/session-report` refuses while any line is unmarked. A mark is never proof: `team-check` runs each Run command again." Then one more paragraph, word for word: "Mark each objective the moment its command passes. Never keep your marks for the end. A mark is its tick and its `Shown:` line. Your marks show me your progress live. Launched again on this mission, you resume from them. A marked line is done. Your work starts at the first one unmarked. Your marks start no other mission. One needing yours waits until you stop, checked."
7. `## Report` — "When every objective is marked, run `/session-report`." Then each part its report holds beyond what changed, and each check with its proof, one line each.
8. `## Rules you keep` — its closing rules, by its drive. Every mission's open with: "Fast matters: never idle, and never wait on what runs beside you. You run the test files you changed, and each your objectives name, each once. No run of yours passes five minutes without my lead's word. Past 70 percent of your context, say what is left, then stay idle. My team's push finds every other red."
   - A regular drive → technical choices are yours; one that changes what a person sees comes to me first. Talk to me through `/2-clarify`. Never write outside your folder, but the marks in your objectives file, and each failing run kept beside it. Never commit. Another session's change outside your folder is ignored, never repaired. When I say you are done, run `/9-session-stop`.
   - An autonomous drive, extra work included → technical choices are yours. Session <its number>, my <driver, or team's lead>, drives you: your questions and your finish go to it, never to me. Ask your question, then stay idle: it answers in your pane. Only a prototype's picks and a ruling on how a flow behaves reach me. Never write outside your folder, but the marks in your objectives file, and each failing run kept beside it. Never commit. Another session's change outside your folder is ignored, never repaired. Once your report is written, your move is a Wait naming session <its number>. Stay idle: it checks your work, then runs `close-session` on you. That session not launched yet, as when a thinker writes a waiting team's missions → it carries no number: "My <driver, or team's lead> drives you: the session that launched you, named `by` in your own `record.json`.", and its Wait names that session.

## Step 3b — Write its objectives

Write `missions/<id>-objectives.md` in my folder, beside its `file`, with the Write tool.

```
# <id> — <name> · objectives

- [ ] <an end state>
  Run: `<command>` → <what it prints when the line holds>

- [ ] <an end state>
  Yours: <what I judge, and where I see it>
```

One `- [ ]` line per end state the whole mission reaches. Each takes one proof under it, Run or Yours. An autonomous drive's mission takes Run alone.

A mission folding several checks holds every flow's lines, each flow's under its own `## <flow's name>` heading. Each line is marked by its own Run. One flow red never unmarks another's lines.

A finish line that one mission alone turns green joins that mission's objectives, as its last objective. Read the finish list first: `python3 .claude/tools/drive.py show NN`.

**Run** — a terminal command its session runs on this Mac, and what it prints when the line holds. It reads or tests, never writes. What it prints proves the whole claim. A build is the work's step, never a Run command: its Run line reads what the build left. It never runs a whole test script: it names the test files the mission changes, as `knowledge/0010-playbook/0015-coding/the-coding-axioms.md` axiom 8 rules. Each runs through its package's runner, as `knowledge/0010-playbook/0015-coding/coding-protocols/protocol-testing.md` step 9 says. Every line a command can prove is a Run line.

A check mission changes no test file: its objectives name each test file that proves its flow, and it runs them itself. It never passes a flow on a passing line it read.

A Run line proves on demand. A check on a condition sets that condition itself, like a threshold set low for one run, and never waits for it. Every end state holds on a calm Mac: one needing a busy or starved Mac never ends.

A mission naming a new test file takes one more objective per file: its failing run, kept before the code exists. Its session saves that run, with `--test-reporter=tap`, as `missions/<id>-red-<the test file's name>.txt`, beside its objectives. Its Run line counts it: `grep -c "^ *not ok" <that file>` → `1` or more. It shows the test can fail, never that it fails for its rule.

- ✅ `` Run: `grep -rn "No login anywhere" knowledge/` → prints nothing ``

**Yours** — what only I can judge, because no command shows it: what a person sees, what a word means, which hit may stand. A prototype mission's is the winner I locked in. Thinking work's is my agree on its wave.

- ✅ `Yours: each of the 52 hits left standing, named with why, in one wave`

Each line claims only what its proof shows. A word like "every" is part of the claim, so its proof shows every one. A result, never a step: what exists, where it shows.

The session marks a Run line done itself. A Yours line is marked only on my agree.

## Step 4 — Write it as me

`.claude/rules/talking.md` rules the voice, under "Writing for another reader". Follow it.

A session not launched yet is named by its mission's id, its name or its purpose, never its number, as `launch` says under "Every message".

## Step 5 — Start its notes

Write its `file` with one heading, `# <id> — <name> · notes`, and one line: what it will build.

A finished session adds what this mission must know, one bullet each.

When it is ready, or about to be, the notes become the mission. None of them stays behind as notes.

## Never

Never invent a ruling. A decision not yet made is asked, never written.

Never do the work itself.
