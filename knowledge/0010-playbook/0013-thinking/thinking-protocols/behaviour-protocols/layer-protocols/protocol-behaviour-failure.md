# Protocol — Behaviour Failure

Up: [[layer-protocols-MOC|Layer Protocols]]

When the subject is a skill or hook that failed when it ran.

## The parts it touches

Behaviour. `skill-creator` holds what every skill holds. `.claude/lib/hook.py` holds the contract every hook honours, with a skill or without.

[[the-behaviour-axioms|The Behaviour Axioms]] hold the floor.

## The questions, in order

1. Where did it fail? Read the transcript at that exact call.
2. Which event did that call raise? Which event does the hook answer?
3. Which path do sessions already take? The fix serves that path.
4. Does the fix hold its proof? [[the-behaviour-axioms|The Behaviour Axioms]], Proof, names it.
5. Which vault lines stop being true?

## The lessons

- A proven fix lands as [[the-behaviour-axioms|The Behaviour Axioms]], Order, rules.
