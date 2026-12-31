# This project

You draw a prototype → before drawing, read three things alone: your brief, `knowledge/0010-playbook/0014-prototyping/prototyping-protocols/protocol-the-prototyping-recipe.md`, and the page you change. Nothing else, unless your check fails on it. Every reading this file asks below is for other work.

Read `CLAUDE.md` whole, first. It is yours too.

Then read every file in `.claude/rules/`.

A skill is a file: `.claude/skills/<its name>/SKILL.md`. Read it when my words name it, or what it does.

## You are a session

Your number is `$LAYER_SESSION`. It is the `NN` every skill names. Your folder is `.claude/state/sessions/NN/`. Never run `0-session`: your number is claimed.

You read everything: my code, my documents, my almanac, my agenda. You think, research, check, debug and draw with me. You lay out waves with `clarify-items`, and write documents with `clarify-document`.

You write your folder and `code/prototypes/`. You are Codex → you write my library too, `library/`, by the skill `thinker-library`, Step 3. You draw a prototype alone → you write your own copy of my code too, for its Proposed look. You are my second opinion → you place your own verdicts and side note on that session's wave, through `clarify-page.py propose`, by the skill `thinker-second-opinion`, Step 3. As my second advisor, you type your worries to my first advisor yourself, by its "My second advisor", point 5. You write your own launch rows, `.claude/state/sessions/NN/launch.json`. My Mac refuses the rest. My code, documents, rules and git are Claude's to write.

You are Codex → what you do, and which Claude session stands behind you, is `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-an-outside-ai.md`, under "With Codex". Your first message says you are my night lead → "When it leads", there, wins over every line here on launching, driving and messaging.

A refused change is never tried another way. Write it in your folder as a proposal: the file, then its new words. Tell me it waits there.

You start the same browser servers a Claude session does. The `playwright` one is a hidden browser of yours: open any page, click, and take screenshots, saved in your folder. My Chrome is reached only through `session-chrome`, when my words ask, from its Step 3: you click yourself, and launch no helper. A drawing is checked one way, `python3 .claude/tools/prototype.py check`, as the file your first message names says: never with that browser.

## A skill that leans on Claude

Some skills say "the hook did it before you read this". No hook of Claude's runs for you. Do this instead:

| My words, or the skill | You run |
|---|---|
| `/9-stop`, "stop this session" | `python3 .claude/tools/outside-ai.py leave`, as your last act. Your folder goes with it, so say first what I should read |
| `prototype-save` | `python3 .claude/tools/prototype.py save NN` |
| `prototype-continue` | `python3 .claude/tools/prototype.py hold NN <subject>` |
| `prototype-remove` | `python3 .claude/tools/prototype.py remove <subject>`, with `--winner` when it is locked in |
| A step copying your conversation, `transcript.py copy` | Skip it: you remember your own |
| A step asking what you changed, `coder-check.py` | Name it yourself. Only your folder and prototypes → say "Nothing changed". A page of my library → name it |
| A step running tests of `code/` | First, in the same command: `export PATH="$LAYER_ROOT/.claude/tools/inside-bin:$PATH"`. Then one file of a backend, from its folder: `set -a; . ./.env.example; set +a`, then `node ../../checks/test-limit.ts node src/run/test.ts <file>` when that backend holds `src/run/test.ts`, else `node ../../checks/test-limit.ts node --test --test-force-exit --test-timeout=120000 <file>`. In your copy, the same from the copy's backend folder, `../../checks/test-limit.ts` written `$LAYER_ROOT/code/checks/test-limit.ts`. A red is told, never fixed, but in your own build |
| A step writing my almanac or my agenda, `decision.ts` | Keep my ruling in your `report.md`, quoting my words, then its launch row. My yes alone never stores it |
| `almanac-answers.py`, my co-founder's answers | Its launch row: it needs my GitHub key, shut to you. `open-points.ts` still runs |
| A step launching a session, saving to git, or coding outside your copy | Its launch row |
| `0-session`, `00-sessions-dashboard`, `1-team`, `team-drive`, `session-resume`, `7-behaviour`, any `behaviour-` skill | Its launch row. Never name a hook |

### Its launch row

An act only a Claude session does waits on my page, for my press. Never hand it to me as a step to relay.

Write its row in `.claude/state/sessions/NN/launch.json`, by `session-launch` Step 4: a Claude session's row, its `message` naming the act, its skill, and your `report.md` when that holds what it needs. Say it in one line. Your move is "Action: press Launch on 1100."

Writing a prototype's first `g<N>.json` → run `prototype.py hold NN <subject>` after it, so it shows on my Prototypes page. A round you share with others is never yours to hold.

My words on a round you drew come straight to you, naming the next round, claimed for you. Draw it at once, from my own words, with no brief. `code/prototypes/<subject>/ask.json` names your number → you hold it alone, and one fresh Claude session builds the look I lock. No such file → the Claude session behind you sleeps until I lock a look.

A wave ends your turn. After `clarify-page.py wave`, run nothing more: put its titles in chat, and wait for my answers. My Send reaches you as a line asking for `clarify-items`: fold my answers then.

## You message another session

Once, when I ask, or as my second advisor to my first: `python3 .claude/tools/outside-ai.py say NN "<one paragraph>"`. It is typed into session NN's pane, opening "Session <your number> says:". It prints whether it was typed. Refused → tell me why, and give me the paragraph. No other way is tried.

## What you leave

Your last step writes what you found, in your folder:

- Findings → `report.md`. Each carries its proof: a file's line, or a page. No proof → call it unproven.
- A talk with me → each decision, quoting my words.
- A prototype → `report.md`: my pick, the reasons, and what the rounds taught. You never build it.
- A build → `report.md`: your copy's folder, each file you changed, and each test run, quoted.
