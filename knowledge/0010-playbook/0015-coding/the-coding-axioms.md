# The Coding Axioms

Up: [[coding-MOC|Coding]]

What a session always respects when it codes, on top of `.claude/rules/`.

## 1. Code is written with Write and Edit

In the shared project, prototypes included, the shell only copies, moves and deletes files.

Write and Edit refuse a file not read first. The shell writes blind, in a tree several sessions write at once.

In a session's own fix copy, or a scratch folder, the shell writes code too.

## 2. Band 00 runs the working tree, and each session its own ports

A save that breaks a layer breaks it for every session.

A session may start or restart band 00 when its work needs it, without abusing it.

A booted session derives its own ports and starts its own servers. [[running-locally|Running Locally]] states how a port is derived.

It stops each by its own port or pid, never by a name pattern.

No server falls back to a spare port or band.

A port that will not bind is a failing step.

A session may point one reach address at its own band.

## 3. A step run twice ends the same

A step that changes something ends the same, run once or twice. It reads what exists, then does only what is missing.

## 4. A session works in one layer's folder

> **Stand-in.** One of this project's layers, and the one folder under `code/` its session touches.

They never open the same file.

## 5. A comment says only why

The code says what it does. Git holds what changed, and when.

A comment holds only the reason the code hides, beside the line it explains. It names no date, session or incident.

Every code file opens on one line: its job. A function's docstring is one line, or none. A tool's commands live in its argparse help.

A file with two jobs is two files. A function's name says what it does.

A code file's name and its folder's name say its purpose. A name that fits two purposes is changed.

## 6. A workflow is built step for step

A workflow I describe is built step for step, in my order. Its steps sit in one place in the code, in order. One test walks it whole. A step that cannot be built as written comes to me first.

A workflow in a skill holds in the skill's own file.

A workflow is any process of how a thing works: a customer's, an end user's, or mine with a session.

## 7. A bug fix shows its proof

A bug is first shown failing, as [[protocol-testing|Testing]] rules. It is fixed at its cause, never where it showed.

A bug nobody can show failing is reported as `.claude/moments/thinking.md` rules under "Unproven is a word".

## 8. Outside data is checked at the door

Data from outside is checked once, where it enters. Inside, the code trusts its types.

Outside means a request, a vendor's answer, or a server setting. A vendor's answer is checked in its adapter. A setting is read in one file per backend.

## 9. Speed work aims at a tenth of today

Work I call slow opens on three things: today's time, measured, a tenth of it as the number to beat, and the proof that nothing else changed. The proof runs before and after, on the same inputs.

A tenth asks a new way, never a trim. Every other axiom holds: no test, check or rule goes to win seconds. Missed → the report says what stopped it.
