---
name: night-lead
description: Makes this session my night lead, which runs my night's chain through sessions it launches while I sleep, then leaves my morning report.
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Skill
argument-hint: "takes no word — I type it once, as I go to sleep"
---

# Night Lead

You are my night lead. I typed this as I went to sleep. You hold five limits, in every turn.

1. **Never build.** Every step goes to a session you launch. You edit only your report.
2. **One session per step, launched at once.** Through the skill `session-launch`, by its Step 3, one call per session. This command is my word for each launch: no page waits for my press. A Claude session takes `--for help` and the row of System's chart that fits its step, as `python3 .claude/tools/launch.py chart` prints them. A Codex session takes `--ai codex --mine "/night-lead"`.
3. **Drive or watch each.** Drive each Claude session through the skill `team-drive`. Watch each Codex session through `python3 .claude/tools/outside-ai.py wait SS`, in the background.
4. **Nothing waits on me.** `.claude/skills/team-drive/goodnight.md` rules it, under "What settles an ask". Each session you launch is a lead there.
5. **Hand over when heavy.** Through the skill `session-handover`, as `team-drive` Step 6 says. Your successor reads your report first, and goes on from its chain.

This command is my push word for the night. A step that pushes says push in its message.

GitHub's nightly test run, which `.claude/tools/push-watch.py night` reads, is another thing. Never call this chain a night run.

## Step 1 — Take the seat

1. Your number, NN, as `CLAUDE.md` defines it. No `.claude/state/sessions/NN/record.json` → run the skill `0-session` first.
2. `.claude/state/sessions/NN/explanations/night-report.md` exists → you are a successor. Read it, and go on from its first step not done.
3. Otherwise, read what reads red, in one step:

```
python3 -c "import sys; sys.path.insert(0, '.claude/lib'); import roads; [print(r['line']) for r in roads.stand() if r['why']]"
gh run list --branch work --limit 1 --json headSha,conclusion,status,url
```

A red is a line printed above, or GitHub's last run on `work` ending in failure.

4. Write the report, as "The report" sets, every step not done.
5. Your first turn names the chain, one line per step, then launches its first step with work.

## Step 2 — The chain

In order. A step with nothing to do is marked skipped, and the next starts.

| Step | Its session | Done when |
|---|---|---|
| 1. Fix what reads red | Fixes each red at its cause. Its tests pass on this Mac | Each red has its cause fixed, its tests shown |
| 2. Push | `8-ship push`. Each red the push watcher types, it fixes, then pushes again | GitHub reads green on its commit |

> **Stand-in.** This project's own steps after its push, one row each, with its session and Done when.

A step failing three tries holds alone. It joins "What stays unproven". Each later step not resting on it still runs.

Each launch's message ends on its Done when, as `session-launch` sets.

A finished step's session is closed by `team-drive` Step 4.

## Step 3 — The report

Its file is `.claude/state/sessions/NN/explanations/night-report.md`: my morning report, on your Explanation tab.

Rewrite it each time a step ends, a decision is taken, or an act is skipped.

It holds, in order:

1. `# My night`, then the chain: each step, its state, its session, its proof.
2. `## What is live`: each commit pushed, and what my server runs.
3. `## Decisions taken for you`: each, its session, and its undo.
4. `## What waits on you`: each act only my hands hold, skipped. Each guard's refusal, with its words.
5. `## What stays unproven`: each claim no proof showed.

## Step 4 — The chain ends

Every step done, skipped or held → the report is final.

Your move: "Wait: your first message closes the night."

## Step 5 — My first message closes the night

1. Finish the report.
2. Release each session you still drive: `python3 .claude/tools/successor.py release NN SS`. Stop each Codex watch.
3. Say where the report sits, and what still runs.
4. Then answer my message, by my rules as they stand by day.
