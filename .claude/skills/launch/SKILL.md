---
name: launch
description: Launches other Claude Code sessions or browser panes for me, each in its own iTerm pane. "Launch a session" and "Clone session 01" mean this skill. Never a subagent.
argument-hint: "[the sessions or sites to open, and what each does] — omit to open the sessions the work in hand needs"
allowed-tools: Read, Write
---

# Launch

## Step 1 — Know my number

Your number, NN, as `CLAUDE.md` defines it.

Read `.claude/state/sessions/NN/record.json`.

No record → run the skill `0-session-start`, then go on.

## Step 2 — Decide the panes

I may be precise, or vague. Vague → decide the sessions the work needs.

One session is one pane. One site I want shown is one pane.

One pane → step 3. Two or more, or a clone → step 4.

## Step 3 — One pane opens at once

My advisor's row never opens here. It always waits on my page, even alone, as a clone's does: step 4.

A session:

```
python3 .claude/tools/launch.py session --name "<one to three words>" --message "<its first message>"
```

A site: `python3 .claude/tools/launch.py browser --site <site>`. Add `--name` only for a name I gave.

A page of this layer names itself.

Add a flag only for what I named, but model and effort. Every other value keeps its default.

I name no model or effort → set both to fit the job, the cheapest that does it well. A long document, a deep research or a large plan takes a strong model on high. Name the pick in the chat line. My named values always win.

- `--number` — two digits. Only missions and helpers take a team's ten.
- `--account` — one of this Mac's accounts, by its number.
- `--model` — any model id Claude Code knows, as `claude-opus-5-5`.
- `--effort` — `low`, `medium`, `high`, `xhigh` or `max`.
- `--from` — a session number.
- `--where` — `right`, `left`, `down`, `up`, `tab` or `window`.
- `--for me` — a session I work with myself. My advisor's launch needs it, or `launch.py` refuses: clear work goes to my driver, by `my-advisor` Step 2b.

A site is a port on this machine, or any address.

A session prints its pane, then its number once it holds its message.

Say one line: "Session 07 started, below me, on Fable high." Stop.

## Step 4 — Two or more wait on my page

The file is `.claude/state/sessions/NN/launch.json`. Write it with the Write tool.

It exists → read it first. Keep every key it holds, as it is, not only `rows`: the page keeps my planned pane moves in `moves` and `layouts`. Keep every row, as it is. Add mine after them.

```json
{"rows": [
  {"name": "docs skeleton",
   "message": "Read CLAUDE.md, then build the skeleton I describe below."},
  {"kind": "browser", "site": 3000}
]}
```

A session row takes `name` and `message`. Add `n` or `account` only when I named it. Add `model` and `effort` always: mine when named, else fit to the job as Step 3 sets. A calling skill may also set `n`, the row's seat, as `another-team` does. A mission's row never sets it: `.claude/lib/launch.py` picks its seat. Add `"drive": true` only when I asked it to self-drive.

A clone of session XX, "Clone session 01", is always a row on my page, even alone. It adds `"clone": "XX"`. Its name is the one I gave, else `clone-of-XX`. Its message is `/clone-session XX <its name> <the work I gave>`.

A browser row takes `site`. Add `name` only when I named it. The page proposes `NN-browser-K`.

The page shows the rest picked, and gives it at launch: the order's next account, the model and effort set on 1100/system, each pane below the one before. A pill I never pressed follows System until its row launches.

A plan's page is `schedule.py`'s: `python3 .claude/tools/schedule.py plan NN` puts a row there for every mission of every stage, each naming its mission, and its model and effort. Write no row of a plan's mission yourself. A press or a fire launches its ready missions alone, in the plan's order, as many as seats are free.

1100 hears the file. The page shows in my hub, with a white dot on its number once this session's turn ends, until the rows are gone.

List the rows in chat, one line each: its name, and its number or account when I named one. Your move is "Action: press Launch on 1100."

Who launches a plan's ready mission: `knowledge/0010-playbook/0011-teams/the-stages.md`, under Every plan runs by need.

A plan I handed you, as my team lead, waits on a page holding one key more: `{"after": "needs", "rows": [...]}`. A fire sets it on what is left. Its button reads Schedule, and a press launches nothing. You fire it once a mission is ready, as `1-team` Step 7 says, so nothing waits on my press. Each row is mine to change until its mission launches. Your move is a Wait, like "Wait: B1 stops, and I check it. I then launch C1, which needs it."

A plan's page never comes down: its missions not yet ready wait there. Any other page found not ready before my press comes down at once, scheduled or not. Delete `.claude/state/sessions/NN/launch.json`. My edits on it go with it. Your move is a Wait naming what brings it back, like "Wait: the three helpers report. I then put their page back." Once it is ready, write it again, as this step does. Its move comes back with it.

## Every message

`.claude/rules/talking.md` rules its voice,
under "Writing for another reader". Follow it.

One paragraph, no line break.

Read every file it names. Never state a fact from memory.

It names a session's number only once that session runs.

A session not launched yet is named by its name or its purpose, never its number. I may change a row's number on my page, until my press.

- ❌ "Session 30 leads my docs team." Its row waits on the same page.
- ✅ "My docs team's lead writes the docs pages."
- ✅ "Help session 20 on its tests." Session 20 runs.

## Never

Never boot two or more panes yourself. The page launches them, when I press Launch, or when you fire a plan I handed you.

Never write where a row lands. I place each row on the page.
