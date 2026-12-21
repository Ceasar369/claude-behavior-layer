# Protocol — Testing

Up: [[coding-protocols-MOC|Protocols]]

Test code, in any layer: a test file, from its first line to its proof, and the tests any code runs while building, then at its end.
Run by: `verify-code`, `coder-backend`, `coder-behaviour`, `coder-screen`, `team-mission`, `team-stages`.

## The parts it touches

The test files beside the code in hand, named as [[the-tools|The Tools]] rules.

Their package's `test` script, and the runner it calls.

## When a test is written

The default is no new test. A test is written for one of five reasons alone.

1. A result is wrong, or a value goes to the wrong place.
2. A person sees or does what is not theirs.
3. A caller's code gets a wrong answer or error.
4. Data is lost.
5. A bug that really happened.

Beside these, one test walks each flow I ruled, from its start to its end.

A test proving a listed rule names its ID in its title.

Nothing else gets a test. No sentence on a screen or in an email, unless the law or a vendor sets its words. No colour, no order on a screen, no code read as text. A test that the code picks the right sentence stays.

What types, lint or another test already prove gets none: the existing test is extended.

One test proves one behaviour, once, the way it is used. It may serve several sentences or rules.

A test file takes 30 seconds at most on GitHub. Its tests share what they build.

A new test file's first line names its reason, as `// Reason: data. …`. Lint refuses one naming none.

`code/` holds 600 test files at most. Past it, a new one folds an old one first, or lint refuses it. Only I raise it.

Whatever removes a feature removes its tests in the same change.

This holds for `.claude/` tools and the host too.

## The steps, in order

1. Place the test beside its code. Its package's `test` script runs it with no edit.
2. Write what its user observes. Its expected value comes from my requirement, worked by hand.
3. See it fail first, and keep that run.
4. Run the files you changed, and those reading what you changed. A green run stands until a file it reads changes. Then pass your kind's gate once, as [[the-tools|The Tools]] names it. A mission with a tester runs its own new test alone: its tester runs the rest, and the gate.
5. A failed test stops there. A pass on a second run still failed. Nothing is skipped or cut off.
6. Prove it: each test's failing run, then its passing run, quoted.
7. My push word sends the commit, and its reds are fixed, as [[protocol-deploying|Deploying]] rules in steps 3 and 4.

## The lessons

Nothing sits here.
