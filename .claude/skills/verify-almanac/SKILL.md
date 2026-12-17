---
name: verify-almanac
description: Rechecks each almanac box no changer read, the stale boxes, name by name, in this one session; draws each built flow with no file.
argument-hint: "[group codes, as M5,S12] — omit for every group"
allowed-tools: Read, Write, Edit, Bash, Skill
---

# Verify Almanac

One session does it, name by name, never by file or by day. It redraws a flow whole only when a step of it changed.

A changed name is read once, by its changer, through `verify-almanac-touched`. This one reads what no changer read.

## Step 1 — Find the stale boxes

1. Your folder is `.claude/state/sessions/NN/`.
2. Outside a plan's mission, run `git status --porcelain -- code ':!code/almanac'`. A line printed → a session that wrote code has not stopped, and the almanac rechecks once, after code stops moving. Say "Refused: code sits unsaved until its session stops:", then each line. Stop.
3. Run `node code/almanac/tools/stale.ts`. Group codes given → add `--groups <codes>`. Each line at the margin is one stale name: `<file>#<name> · <why>`. Its boxes sit under it: `<key> · <box> · <words>`. A box whose words changed sits under `its words changed`: read it, then mark it with `--read --flow <key> --box <box>`. The last line names each flow drawn but never checked: no stale name. A key opening `walk-` is a walk, under `code/almanac/walks/`. `stack` is the Stack, in `code/almanac/src/stack.ts`.
4. Run this. A built flow is any rulings `.json` under `code/almanac/flows/<group>/`. Each line it prints is one built flow with no drawing:

```
node --input-type=module -e "import { existsSync } from 'node:fs'; import { folderOf, fileOf } from './code/almanac/src/almanac.ts'; import { readFlows } from './code/almanac/tools/read-flows.ts'; const a = readFlows(); for (const g of a.groups) for (const k of g.flows) { const p = 'code/almanac/flows/' + folderOf(g) + '/' + fileOf(a.flows[k]); if (!existsSync(p)) console.log(k + ' no file: ' + p); }"
```

5. Group codes given → keep only their flows.
6. No stale name, and no built flow lacks its file → say "No almanac box reads stale." in one line. Stop.

## Step 2 — Size it

Count the stale names, and `node code/almanac/tools/stale.ts --count` its boxes.

Say both counts in one line, with the flows they touch.

Past what this one session can read → say so, and ask me: several runs, by group codes, or a team. `knowledge/0010-playbook/0013-thinking/the-hand-over.md` rules it, under "How it goes out". Start no session yourself.

## Step 3 — Recheck each stale name

Take each stale name once, the name with the most boxes first.

1. Run `node code/almanac/tools/where.ts "<file>#<name>"`. It prints the name's lines; read them. A refusal names where its code now sits, when it does.
2. Read each box under it against that code, as `code/almanac/flows/README.md` sets a fact. A box the code made wrong → correct it from the code, with Edit. A renamed name → its citation takes the new name. A box still true → leave it.
3. Run `node code/almanac/tools/stale.ts --read "<file>#<name>"`, the new name for a renamed one. Every box citing it is marked read. A box left wrong is never marked: narrow the mark with `--flow <key> --box <id>`.
4. A flow whose every stale box is read → set its `proof.checked` to today and your number. A walk's `proof.checked`, and `STACK_CHECKED`, alike.

The change removed a step, added a person, or moved money another way → that flow is redrawn whole, by you, as `code/almanac/flows/README.md` sets. Its proof reads `drawn`, today, never `checked`. Name it to me.

A built flow with no file → draw it, the same way. A built flow with no code found → its file stays unwritten: name it.

These edges hold, word for word:

- A fact no file proves → leave it out.
- A flow beyond repair → it stays unchecked, and the report names it.

## Step 4 — Finish

1. Run `cd code/almanac && node ../host/test-limit.ts node --test test/flows.test.ts`. A walk changed → `node ../host/test-limit.ts node --test test/walks.test.ts` too. A red stops here.
2. Run `node code/almanac/tools/stale.ts`. No rechecked name prints, but a box left wrong.
3. Run `node code/almanac/tools/counts.ts`, and quote it.
4. Run `python3 .claude/hooks/8-ship.py recount`. 1100's Almanac count follows.
5. Say each flow corrected, each marked checked, each redrawn, and each box left stale, one line each.
6. Never commit.
