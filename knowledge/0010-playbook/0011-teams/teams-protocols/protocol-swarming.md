# Protocol — Swarming

Up: [[teams-protocols-MOC|Protocols]]

Known parallel work: when one big task holds no thinking left, and splits into pieces.
Run by: `session-helper`, `session-new`, `team-mission`.

## When it applies

Every ruling the work needs is made. Work still holding a choice is never swarmed.

Nor is building whose pieces touch: two that write one file, or need each other's result, are one session's, as [[the-hand-over|The Hand-Over]] rules.

## Why sessions, not subagents

Subagents share their session's number, so its ports. Their browser tests run one at a time.

Each session takes its own ports, as [[the-coding-axioms|The Coding Axioms]] rules in axiom 2. Their tests run side by side.

## The steps, in order

1. **Split the work into pieces.** No two pieces write one file.
2. **Brief each piece.** One target, the files it writes, and its finish: `.claude/moments/writing.md`, "Writing for another reader". The brief lists each subagent's exact edits.
3. **Launch through the skill that already launches.** A helper through `session-helper`, of its swarmed kind. A mission through its plan's launch page, on the model that kind names.
4. **Each session spreads its piece over subagents.** Each subagent takes one exact list.
5. **Wait for all at once.** Each session writes its results file, and types into no pane. You wake once, as `team-drive` rules under "Helpers launched together".
6. **Rerun every proof a session reports.**
7. **Stop each session once its proof holds.**
