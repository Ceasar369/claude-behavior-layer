# The Behaviour Axioms

Up: [[behaviour-protocols-MOC|Behaviour Protocols]]

The floor every file in `.claude/` sits on.

## Cost

Choosing which skill to run is a tax, paid before any work.

Every boot load earns its place. What every session loads, every session pays.

A skill that does two things is two skills. One file beats three.

A skill never grows into a tree of ifs. A branch that grows becomes its own skill.

The bare command does my common case. A skill takes a small, closed set of words.

A change is heard, never polled. A write tells 1100, and an open page redraws.

A timer only rechecks what no file carries.

A fix changes the rule that failed.

## Reach

A skill stands alone. No router stands before it.

A thing two skills need moves to `lib/` when the second needs it.
One module defines it, as `.claude/rules/thinking.md` rules under "The least that works". Its docstring says what it holds, and why.

## Families

Every skill family sits on one digit, D, so ten families at most.
Its router is `D-name`, its children, each named for what it does.

A family is walked one run first, end to end. A child never decides what is mine.

A page is 1100's, never a family's.

The thinking family has no page.

Every family folder holds `<family>-protocols/`. Its axioms, when it has any, sit in `the-<family>-axioms.md`.
Other documents sit beside them.

A family's router does three things.
It reads its family's folder, and what picks a child. Every child it calls in that turn holds the folder's law.
It calls children in order, passing each what the last returned.
It keeps its family's state file, when it has one.
Any other work is a child's.

## Digits

A leading digit marks a family's router, or a lone skill I type all day. Each leading number marks one skill. I give it, never a session.

| Skill | Its digit |
|---|---|
| A family's router | Its family's digit |
| A child | None |
| A lone skill I type all day | The digit I give |
| A rare skill | None |
| A number naming a band | No digit |

## Proof

The session proves every behaviour change itself, before it lands. Never me.

| Change | Its proof |
|---|---|
| A skill | A fresh pane runs it, its output quoted |
| A family | A fresh pane walks one run |
| A hook fix | A throwaway project in `/tmp` |
| A boot load | A fresh session's context, before and after |
| A page | [[protocol-a-page-on-my-phone|A Page On My Phone]], then [[protocol-a-fast-page|A Fast Page]] |

Unsaid, a fresh pane runs it.

When only my hands can, it gives me an exact matrix.

A running session is never borrowed, nor named in a test. A pane opened for a test closes when the test ends, with its record.

The session drives its test sessions itself, through `team-drive`. I am never asked to.

## Order

A failure first asks which existing rule should have prevented it.
Skipped → fix how it reaches sessions. Misled → fix its words. No rule for the kind → write one for the kind. Never a rule for one case.

A change starts from what I mean. The session clarifies until it understands.

It prototypes only what changes what I see. Otherwise it skips the prototype.

It clarifies again when a prototype or a discussion needs it.

It then summarizes what was agreed, and plans two steps: build, then test it whole, each with its skill.

A fix first reads its failure in its transcript or log. No test session runs before the build.
Name the event the failed call raised. Name the event the hook answers.
Name the assumption that failed, then list every other place resting on it. A fix is proposed only then, and covers them all.
A fix serves the path sessions already take.

A fix reaches running sessions only once proven. It never interrupts real work.

A fix is built in its session's own copy of the layer, never in a live file. `.claude/tools/fix.py` makes the copy.
A live layer file refuses every edit but a landing's.

A build moves in order, inside the copy: try it, write it, test it whole.

A page is tried first, on the copy's made-up sessions folder, until I lock it.

A fix's tests run in its copy. Real work's tests never wait behind them. One full run tests the whole.

A proven fix lands whole, in one step, once its check refuses nothing. One that is mine, by `.claude/rules/thinking.md` under "Settled is decided by the session", waits for my ruling first. Its check first says what lands, and who could trip. The session shows its lines in its turn, then lands. Its undo is kept.

A landing never breaks what a running session already read.
The new way lands beside the old. The old goes in a later landing, once no session that read it runs.
A changed rule reaches only the sessions started after it.

The doctor runs on my word alone.

## Writing

Editing means deleting. Read the whole file. Delete what nothing reads.
A comment describing changed behaviour is worse than none. An import nothing uses is a defect.

A name says what its thing is, or does.
One thing wears one name, everywhere it appears.

A permission rule never approves code that runs on the machine. A hook needs none, nor a tool a hook calls.
Never widen one.

Each folder in `.claude/state/` is named for what owns it. Nothing sits loose.

A folder in `.claude/` whose layout is ours stays flat until it passes nine files. Only then does it take subfolders. `.claude/skills/` is Claude Code's: one folder per skill. So is `.claude/agents/`: one file per agent a session sends, its model, effort and tools fixed in it. So is `.claude/mods/`: one plugin per mod.

Python 3 and its standard library, and two packages: iterm2 and cryptography.

TypeScript writes a mod, and a mod only calls Python.

The phone tool drives the Simulator through AXe, an outside program. Swift writes its one turning test, `.claude/tools/phone/Taps/Taps.swift`, and the empty app hosting it.
