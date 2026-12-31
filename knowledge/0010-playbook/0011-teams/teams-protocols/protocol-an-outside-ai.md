# Protocol — An Outside AI

Up: [[teams-protocols-MOC|Teams Protocols]]

When work goes to an AI of another company.
Run by: `session-launch`, `4-prototype`, `prototype-generation`, `prototype-lock-in`, `team-stages`, `thinker-second-opinion`.

## What it is

It is a session like any other: a number, a pane, a folder, my words. I work with it as I work with Claude.

It holds no capability a Claude session lacks. Two lists, `.mcp.json` and `.claude/chrome-servers.json`, give both their servers. The outside AI carries every one.

It reads everything, and thinks, researches, checks, debugs and draws with me. What it may write: `AGENTS.md`, under "You are a session".

As my second opinion, it places its own verdicts and side note on another session's wave, at once, signed by its company's name: `thinker-second-opinion` Step 3. Nothing else of another's wave is its to write. As my second advisor, it types its worries to my first advisor itself: that skill, "My second advisor", point 5.

An act only a Claude session does waits as a launch row on its own page, for my press: `AGENTS.md`, under "Its launch row". I never relay it by hand.

It leads no team and drives nobody, but one Codex session I grant the lead: "When it leads". `/blurb` stays for an AI outside this Mac.

It may take a team's mission, on my words "with Codex". Its plan names it, as `team-stages` Step 7 says. It asks its lead by ending its turn on the question, and marks its own objectives. Its `report.md` is its finish: the plan then reads check.

## With Codex

Every prototype round goes to Codex, unsaid. My words "with Claude" keep a round on Claude. Other work goes to Codex on my words "with Codex" alone.

| Work | Codex does | The Claude session behind it |
|---|---|---|
| A prototype I ask for | Draws and checks every round, from my own words | None. A fresh one builds my pick |
| A mission's prototype | Draws and checks each variation, Mac and phone | Hands over my words, sleeps, then builds my pick |
| Code, with Codex | Writes it, in a copy | A fresh one reviews it, and brings it in |
| Research or a library page, with Codex | Reads, or writes the page | The one that asked opens its proofs |
| Anything else, unsaid | Nothing | Claude does it all |

The most sensitive code stays Claude's.

**Who launches it**

A prototype I ask for: `prototype.py ask`, by `4-prototype` Step 5. Gemini and Claude draw the same way, on my words "with Gemini" or "with Claude".

Any other work: the Claude session holding it, itself, through `session-launch`. It keeps its seat, and stands behind Codex.

A mission's prototype round launches by its work, `--work "A prototype round"`: `launch.py chart` prints its account, model and effort. My words naming others win, `--mine` quoting them. Other work launches on `--mine` quoting my words.

An advisor hearing my words launches nothing. It passes them to the session holding the work, by `thinker-advisor` Step 5.

**While it works**

A prototype I ask for: its drawer follows [[protocol-the-prototyping-recipe|The Prototyping Recipe]], and my words go straight to it.

A mission's prototype: the Claude session hands over my words and the recipe, by `4-prototype` Step 4. One Codex session draws every round, and shows me each. My words on a drawn round go straight to it. The Claude session sleeps until I lock a look.

Other work: Codex shows me its work, and talks with me directly.

The session behind it runs `python3 .claude/tools/outside-ai.py wait NN` in the background. Each turn's end wakes it, naming what Codex left. On a prototype, it waits for the first round alone.

**How it ends**

A prototype I ask for: I lock in a look on its page. One fresh Claude session starts, builds it, and ends its drawer's session.

A mission's prototype: I lock in a look, on the Prototype tab of the one session showing it, the Claude session or its drawer. `python3 .claude/tools/prototype.py status` names it. The Claude session builds it, by `prototype-lock-in` Step 5. Then it ends Codex's session: `/9-stop NN`.

Code: "When it builds" says how.

Any other end, a trial or a replaced drawing: `9-stop` rules it, under "How a session ends".

Research: Codex leaves `report.md`, as `AGENTS.md` rules under "What you leave". A library page sits in `library/`. The session behind it opens each proof it uses, by "How it is checked".

## How it comes back

Any outside AI whose work serves yours is waited on as "While it works" says. Beside the table above, two results come back.

| Work | What it leaves in its folder | Who acts on it |
|---|---|---|
| A talk with me | Its decisions, as `AGENTS.md` rules under "What you leave" | Any Claude session I send there |
| A change it was refused | A proposal, as `AGENTS.md` rules under "You are a session" | A Claude session checks it, then makes it |

## When it builds

It saves Claude's week: Codex takes a mission's many steps, and Claude a few.

**What suits it**

A small, clear change with its tests: a docs table, a missing test, a small screen. A lead may name missions that suit it, in its turn. They go to Codex on my words.

**Who writes**

Codex, in its own copy alone. `python3 .claude/tools/build-copy.py make NN` makes it, beside this project. Its lock refuses my real `code/`.

A change to my tools takes `python3 .claude/tools/fix.py copy NN` instead. Its lock refuses my live `.claude/`. It never changes a test file to pass it. Its reviewer lands it with `fix.py check NN`, then `fix.py land NN`, for `bring`.

It runs its test files there, through our test line, as `AGENTS.md` says. Its `report.md` names each file it changed, and each run.

**Who reviews**

One fresh Claude session, launched once Codex's `report.md` is written. On a plan, it is a mission waiting on the stage's Codex missions, one for all.

It reads Codex's `report.md` and `build-copy.py changes NN --diff`.

- Right → `build-copy.py bring NN`, then it runs each changed test file in my code.
- Small faults → it mends them in the copy with Edit, then brings it in.
- Wrong → its reasons go back to Codex, once, typed by `session-message`.

Its stop commits what it brought. Then `build-copy.py end NN`.

**When Claude takes over**

Wrong a second time, or `bring` refused → the reviewer builds it itself, in my code, by `5-coder`.

Off a plan, the session holding the work launches the reviewer once Codex's `report.md` is written.

## When it leads

On my words alone, one Codex session leads Claude sessions. A Claude session launches it, then grants it: `python3 .claude/tools/outside-ai.py grant NN`. The grant ends with its session.

It writes no code of mine. Claude sessions build, and it judges their work.

Its lock stays whole. Each command it may run passes through `python3 .claude/tools/outside-ai.py lead <tool> …`: it launches, answers, waits on and closes the sessions it launched. Six run at once, at most.

Its turn ends early → its pane is sent on, until `lead-done.md` sits in its folder.

## How it is checked

Open the proof of each finding you use.

A proof does not hold → drop the finding, and say so in one line. A finding with no proof follows `.claude/moments/thinking.md`, "Unproven is a word".

A decision I made there is final, as if made here. It comes back to me in two cases alone: a file or the code contradicts it, or no words of mine stand behind it.
