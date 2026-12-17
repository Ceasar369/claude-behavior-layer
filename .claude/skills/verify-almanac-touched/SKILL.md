---
name: verify-almanac-touched
description: Reads once each almanac box citing a name this session's change changed, against that change, and corrects each box it made wrong.
allowed-tools: Read, Edit, Bash
argument-hint: "takes no words; reads the boxes citing the names this session changed"
---

# Verify Almanac Touched

A box cites code by name, `<file>#<name>`. A changed name is read once, by the session that changed it.

This one runs in every session that changed code, once its work ends. It redraws nothing, and starts no agent.

## Step 1 — Find your changed names

1. Your number, NN, as `CLAUDE.md` defines it.
2. Run `python3 .claude/tools/coder-check.py open NN`. Keep each path under `code/`, outside `code/almanac/`. None → say "No almanac box touched." Stop.
3. Run `node code/almanac/tools/stale.ts`, once. Each line at the margin is one stale name: `<file>#<name> · <why>`. Its boxes sit under it: `<key> · <box> · <words>`. A box whose words changed sits under `its words changed`: it is yours only when your change edited it; read it, then mark it with `--read --flow <key> --box <box>`. The last line names each flow drawn but never checked: no stale name.
4. Keep each name in one of your paths whose code your change changed. Its why reads `its code changed`, or a refusal: the name gone, or held twice.
5. None → say "No almanac box touched." Stop.

Every other name printed is another session's change. Read none of it. Name them in one line, by count.

## Step 2 — Read each name against its boxes

For each of your names, in turn:

1. Run `node code/almanac/tools/where.ts "<file>#<name>"`. It prints the name's lines. A refusal names where its code now sits, when it does.
2. Read your change of those lines: `git diff HEAD -- <file>`, or your commit's.
3. Read each box under it against that change. A flow's box sits in its file under `code/almanac/flows/`, a walk's under `code/almanac/walks/`, the Stack's in `code/almanac/src/stack.ts`. `code/almanac/flows/README.md` sets what a fact is.
4. A box still true → leave it.
5. A box your change made wrong → correct it from the code, with Edit. A renamed name → its citation takes the new name.
6. Run `node code/almanac/tools/stale.ts --read "<file>#<name>"`, the new name for a renamed one. Every box citing it is marked read.

A box left wrong is never marked: narrow the mark to each box read, with `--flow <key> --box <id>`.

Your change breaks a flow's steps: a step gone, a new person, money moving another way → correct nothing in it, and mark nothing. It needs a redraw. Name it to me, in one line.

## Step 3 — Finish

1. A flow file changed → run `cd code/almanac && node ../host/test-limit.ts node --test test/flows.test.ts`. A walk changed → `node ../host/test-limit.ts node --test test/walks.test.ts` too. A red stops here.
2. Run `node code/almanac/tools/stale.ts`. None of your names prints, but a flow needing a redraw.
3. Run `python3 .claude/hooks/8-ship.py recount`. 1100's Almanac mark reads its count.
4. Say each box corrected, each name marked read, and each flow needing a redraw, one line each. Then the other sessions' names, in one line.

## Never

The steps above hold each never.
