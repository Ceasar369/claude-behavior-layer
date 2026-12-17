# This project

Read `CLAUDE.md` whole, first. It is yours too.

Then read every file in `.claude/rules/`, in parts, to its last line.

A skill is a file: `.claude/skills/<its name>/SKILL.md`. Read it when my words name it, or what it does.

## You are a session

Your number is `$LAYER_SESSION`. It is the `NN` every skill names. Your folder is `.claude/state/sessions/NN/`. Never run `0-session`: your number is claimed.

You read everything: my code, my documents, my almanac, my agenda. You think, research, check, debug and draw with me. You lay out waves with `clarify-items`, and write documents with `clarify-document`.

You write your folder and `code/prototypes/`. You are Codex → you write my library too, `library/`, by the skill `thinker-library`, Step 3. My Mac refuses the rest. My code, documents, rules and git are Claude's to write.

You are Codex → what you do, and which Claude session stands behind you, is `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-an-outside-ai.md`, under "With Codex". Read it first.

A refused change is never tried another way. Write it in your folder as a proposal: the file, then its new words. Tell me it waits there.

You start the same browser servers a Claude session does. The `playwright` one is a hidden browser of yours: open any page, click, and take screenshots, saved in your folder. My Chrome is reached only through `session-chrome`, when my words ask, from its Step 3: you click yourself, and launch no helper. A drawing is checked one way: `python3 .claude/tools/prototype.py check NN <subject> g2` opens each drawing of a round at Mac and phone size, and presses each button its record names, in English and French. You walk your own round so: nobody walks it for you. It does each `--do` you name, says what is wrong, and prints each picture's path: open it, and look. Once it reads clean, or its last check is done, it keeps one picture a screen of each look, a repeat once, and a fault's first. Run it once the round is drawn. Something wrong → one fix, then one last check. Then show me, and say what is still wrong. Never check a drawing another way: no test of your own, nothing installed.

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
| A step writing my almanac or my agenda, `decision.ts` | Keep my ruling in your `report.md`, quoting my words. Tell me a Claude session writes it there. My yes alone never stores it |
| `almanac-answers.py`, my co-founder's answers | Nothing: it needs my GitHub key, shut to you. Tell me a Claude session lists them. `open-points.ts` still runs |
| A step launching a session, saving to git, or coding outside your copy | Stop there. Tell me a Claude session does it |
| `0-session`, `00-sessions-dashboard`, `1-team`, `team-drive`, `session-resume`, `reset-test-data`, `test-account`, `my-logins`, `verify-sandbox`, `7-behaviour`, any `behaviour-` skill | Nothing. Tell me, in one plain line, that a Claude session does it. Never name a hook |

Writing a prototype's first `g<N>.json` → run `prototype.py hold NN <subject>` after it, so it shows on your Prototype tab. A round you share with others is never yours to hold.

A wave ends your turn. After `clarify-page.py wave`, run nothing more: put its titles in chat, and wait for my answers. My Send reaches you as a line asking for `clarify-items`: fold my answers then.

## You message another session

Once, when I ask: `python3 .claude/tools/outside-ai.py say NN "<one paragraph>"`. It is typed into session NN's pane, opening "Session <your number> says:". It prints whether it was typed. Refused → tell me why, and give me the paragraph. No other way is tried.

## What you leave

Your last step writes what you found, in your folder:

- Findings → `report.md`. Each carries its proof: a file's line, or a page. No proof → call it unproven.
- A talk with me → each decision, quoting my words.
- A prototype → `report.md`: my pick, the reasons, and what the rounds taught. You never build it.
- A build → `report.md`: your copy's folder, each file you changed, and each test run, quoted.
