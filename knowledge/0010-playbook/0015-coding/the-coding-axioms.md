# The Coding Axioms

Up: [[coding-MOC|Coding]]

What a session always respects when it codes, on top of `.claude/rules/`.

## 1. Code is written with Write and Edit

The shell only copies, moves and deletes files.

Write and Edit refuse a file not read first. A heredoc or `sed -i` writes blind, in a tree several sessions write at once.

## 2. Band 00 runs the working tree, and each session its own ports

A save that breaks a layer breaks it for every session.

A session may start or restart band 00 when its work needs it, without abusing it.

A booted session derives its own ports and starts its own servers. [[running-locally|Running Locally]] states how a port is derived.

It stops each by its own port or pid, never by a name pattern.

A session binds its derived port, and no other.

No server falls back to a spare port or band.

A port that will not bind is a failing step.

A session may point one reach address at its own band.

## 3. A step run twice ends the same

A step that changes something ends the same, run once or twice. It reads what exists, then does only what is missing.

## 4. A vault or docs line reaches me through `coder-check`

A line the vault or the docs should hold, or no longer hold, comes to me as `coder-check` rules.

## 5. Tests, builds and type checks run at the priority Testing sets

[[protocol-testing|Testing]] step 9 sets it.

## 6. A session works in one layer's folder

> **Stand-in.** One of this project's layers, and the one folder under `code/` its session touches.

They never open the same file.

## 7. A comment agrees with what it comments on, and is written well

It says what the vault, the code and the pages actually say and do.

It is never verbose, and needs the least maintenance possible.

Every code file opens with one line saying its job. A file with two jobs is two files. A function's name says what it does.

A code file's name and its folder's name say its purpose. A name that fits two purposes is changed.

## 8. A session runs the tests it changed

Which tests run while building, and its gate at the end: [[protocol-testing|Testing]] step 9.

A whole suite runs on GitHub, at your push. Real tests and looks run after it, by themselves.

A wide check runs its packages' tests beside a team.

Real tests run on a test copy, never band 00. A push makes it, and removes it. No session makes one for itself.

## 9. A command left running wakes its session by a deadline

A command left running in the background arms a wake with a deadline before the turn ends.

That deadline is the session's own. No turn shows it.

Past it, the session reads the run, and stops what hangs by its own checked pid.

## 10. A workflow is built step for step

A workflow I describe is built step for step, in my order. Its steps sit in one place in the code, in order. One test walks it whole. A step that cannot be built as written comes to me first.

A workflow in a skill holds in the skill's own file: its steps follow my order there.

A workflow is any process of how a thing works: a customer's, an end user's, or mine with a session.

## 11. A bug fix shows its proof

A bug is first shown failing, by one test. It is fixed at its cause, never where it showed. The same test then passes. The report quotes both runs.

Two fixes failing the same way: their shared assumption is tested first.

A bug nobody can show failing is reported unproven.

## 12. Outside data is checked at the door

Data from outside is checked once, where it enters. Inside, the code trusts its types.

Outside means a request, a vendor's answer, or a server setting. A vendor's answer is checked in its adapter. A setting is read in one file per backend.
