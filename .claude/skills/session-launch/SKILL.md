---
name: session-launch
description: Launches other Claude Code sessions or browser panes for me, each in its own iTerm pane. "Launch a session" and "Clone session 01" mean this skill. Never a subagent.
argument-hint: "[the sessions or sites to open, and what each does] — omit to open the sessions the work in hand needs"
allowed-tools: Read, Write
---

# Session Launch

## Step 1 — Know my number

Your number, NN, as `CLAUDE.md` defines it.

No record → run the skill `0-session`, then go on.

## Step 2 — Decide the panes

I may be precise, or vague. Vague → decide the sessions the work needs.

One session is one pane. One site I want shown is one pane.

My words ask the launch → step 3, each pane, a clone too. I agreed its item on your wave, and it is a builder → step 3, with `--agreed "<wave>.<item>"`. Neither → step 4, even alone.

## Step 3 — What my words ask opens at once

One call per pane, in any seat, my advisor's too. Several → each `--from` the one before, so each opens below it.

A launch has four parts. Fill all four, and ask me none:

| Part | It comes from |
|---|---|
| Its prompt: its purpose, its role, its mission | My words, as "Every message" shapes it |
| Its account, model and effort | System: no `--account`, and its work's row, by `--work` |
| Its place | My default, right below: no `--where` |
| Its roles | My words, by the next table |

| My words | Its flag |
|---|---|
| I work with it myself | `--for me` |
| It drives itself, or my advisor launches clear work, told to drive it or not | `--itself`: it answers its own questions, and the advisor that launched it follows it |
| Any other session is to drive it | `--for help` |
| None of these | None |

A session:

```
python3 .claude/tools/launch.py session --name "<one to three words>" --work "<its chart row>" --message "<its first message>"
```

A clone of session XX, "Clone session 01". Its name is the one I gave, else `clone-of-XX`. I talk with it myself → add `--for me`:

```
python3 .claude/tools/launch.py session --clone XX --name "<its name>" --message "/session-clone XX <its name> <the work I gave>"
```

Another company's AI → read `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-an-outside-ai.md`, whose "With Codex" says who launches Codex, then:

```
python3 .claude/tools/launch.py session --ai <account> --mine "<my words asking for it>" --name "<one to three words>" --message "<its first message>"
```

`--ai` takes an account, or a company alone, as `codex`, for its roomiest. `--model` and `--effort` only when I named them. No `--for`.

A work `launch.py chart` gives an outside AI takes `--work "<its work>"` in place of `--ai` and `--mine`: it sets the account, model and effort. My words naming others win, through `--mine`.

A site: `python3 .claude/tools/launch.py browser --site <site>`. Add `--name` only for a name I gave.

A page of this layer names itself.

Add any other flag only for what I named.

`python3 .claude/tools/launch.py chart` prints System's rows. No row names its work → take the nearest. Name the pick in the chat line. A model or effort I named wins, through `--mine "<my words naming it>"`, in place of `--work`.

- `--number` — only missions and helpers take a team's ten.
- `--account` — one of this Mac's accounts, by its number.
- `--model` — any model id Claude Code knows, as `claude-opus-5-5`.
- `--effort` — `low`, `medium`, `high`, `xhigh` or `max`.
- `--from` — a session number.
- `--where` — `right`, `left` or `up`. `tab` or `window` on my newest words alone.
- `--for test` or `--for help` — a pane you open to test a change, or to help with your work. Always set it then. You drive it from launch. A helper stops itself, its finish proven; `/9-stop NN` ends any other once its work ends. Your stop lists it while it runs. A mission a lead fires never takes it.

A site is a port on this machine, or any address.

A session prints its pane, then its number once it holds its message.

Say one line: "Session NN started, below me, on <its model> <its effort>." Then Step 5.

## Step 4 — What no words of mine ask waits on my page

The file is `.claude/state/sessions/NN/launch.json`. Write it with the Write tool.

It exists → read it first. Keep every key it holds, as it is, not only `rows`: the page keeps my planned pane moves in `moves` and `layouts`. Keep every row, as it is. Add mine after them.

```json
{"rows": [
  {"name": "docs skeleton",
   "message": "Read CLAUDE.md, then build the skeleton I describe below."},
  {"kind": "browser", "site": 3000}
]}
```

A session row takes `name` and `message`. Add `n` or `account` only when I named it. Add `model` and `effort` always: mine when named, else its chart row's, as Step 3 picks it. A mission's row never sets it: `.claude/lib/launch.py` picks its seat. Add `"drive": true` only when I asked it to drive itself: its pill reads "drive itself".

Another company's AI adds `"ai": "codex-1"`, or the company alone for its roomiest. It takes no `account`, `drive` or `clone`, and `model` and `effort` only when I named them.

A clone's row adds `"clone": "XX"`, its name and message as Step 3's.

A browser row takes `site`. Add `name` only when I named it. The page proposes `NN-browser-K`.

The page shows the rest picked, and gives it at launch: the account, model and effort set on 1100/system, each pane below the one before. A pill I never pressed follows System until its row launches.

A plan's page is `schedule.py`'s, and its missions go out as `1-team` Step 7 rules. Write no row of a plan's mission yourself.

1100 hears the file. The page shows in my hub, with a white dot on its number once this session's turn ends, until the rows are gone.

List the rows in chat, one line each: its name, and its number or account when I named one. Your move is "Action: press Launch on 1100." Once my press launches them, Step 5.

A plan's page never comes down: its missions not yet ready wait there. Any other page found not ready before my press comes down at once, scheduled or not. Delete `.claude/state/sessions/NN/launch.json`. My edits on it go with it. Your move is a Wait naming what brings it back Once it is ready, write it again, as this step does. Its move comes back with it.

## Step 5 — See a team through its start

A work session says back, then starts by itself: nobody drives its start. Its finish, its question or its break wakes you, nothing armed: check it then, and close it. One I work with myself wakes you at its stop alone.

A team you launched, or my press launched from your page, waits on its say-back. You drive it on one topic, its start: `python3 .claude/tools/successor.py take NN SS --topic "its start"`.

Answer its say-back from my rulings, at once, as `team-drive` answers. One nothing settles reaches me with your verdict placed, as `knowledge/0010-playbook/0011-teams/teams-protocols/driving-protocols/protocol-a-target-asks.md` step 3 rules.

It confirmed, and its first step runs → let it go: `python3 .claude/tools/successor.py release NN SS`. Say so in one line.

Another company's AI is never driven: watch it through `python3 .claude/tools/outside-ai.py wait SS`, in the background, and answer its say-back through `session-message`. Its first step runs → stop that watch. Say so in one line.

## Every message

`.claude/moments/writing.md` rules its voice,
under "Writing for another reader". Follow it.

One paragraph, no line break.

It names a session's number only once that session runs.

A work session's carries the say-back line `session-new` Step 5 gives, a helper's and a builder's too: it asks clear work for `session-checklist`. A session I think with never gets that skill. A team's, a mission's, a clone's and a test pane's carry none.

It ends on its finish: "Done when: <end state and its proof> · <N> minutes.", N your estimate. Several → a semicolon between, each with its minutes. A session I think with → "Done when: I agree your wave." A clone, an advisor and a test pane carry none. A row on my page carries one too.

A helper's or a builder's then closes on these words, MM its launcher's number: "Each finish line green → file your report, then run `/9-stop` on yourself, as `python3 .claude/tools/mission-close.py --help` says. Type no report. A line you cannot turn green → stay, and ask session MM." A session I think or work with carries none, nor does another company's AI.

I may change a row's number on my page, until my press.

## Never

Never ready a page for a launch my words asked.

Never write where a row lands. I place each row on the page.
