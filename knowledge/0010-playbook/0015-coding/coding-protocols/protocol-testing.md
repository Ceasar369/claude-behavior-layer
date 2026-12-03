# Protocol — Testing

Up: [[coding-protocols-MOC|Protocols]]

Test code, in any layer: a test file, from its first line to its proof, and the tests any code runs while building, then at its end.

## The parts it touches

The test files beside the code in hand, named as [[the-tools|The Tools]] rules.

Their package's `test` script, and the runner it calls.

## The steps, in order

1. Place the test beside its code. Its package's `test` script runs it with no edit. A script naming its files one by one takes the new name in the same change. A check fails a save when a test file is named by no script.
2. Write what its user observes: an answer, an error, a saved value. Its expected value comes from my requirement, worked by hand, before the code gives one. A test that passes while its behaviour breaks is fixed or deleted.
3. Write only the file's own rows. A backend's runner, `src/run/test.ts`, gives each file a corner: a database of its own, dropped after. It refuses any other database, and `src/base/corners.test.ts` proves it. A backend with no runner leaves no row behind, as The Tools rules.
4. A file reading a whole list takes its own window first, where its package's helper holds windows. That helper refuses a file with none.
5. Wait on the thing itself, never on a count of seconds. A proof run on running machines never waits out a stored time: a test file moves that time instead.
6. A server a test starts listens on this Mac alone. One test refuses any other.
7. A test takes its settings from its package's committed `.env.example`, and makes any key it needs. GitHub's checks read no key of ours.
8. A test for new or changed behaviour is seen failing first. Keep that run. It shows the test can fail, never that it fails for its rule.
9. While building, run only the test files you changed, in the background. A changed file's failing run runs alone, then one green run. Run it again only once it, or code it reads, changed. No turn waits on a run. At the end, run every test file you changed, and each your objectives name, as one group, each once: one run, one worker, one turn. Never a wide run. Past five minutes, it waits for your lead's word. Then pass your kind's gate once.

   | Kind | While building | Its gate at the end |
   |---|---|---|
   | `.claude/` tools, hooks, lib | One file, through `python3 .claude/tools/tool-tests.py run`; the group, as one call naming every changed file | None named |
   | A backend | One file, through its runner; the group, as one run naming every changed file, `--test-concurrency=1` before the script | `pnpm typecheck`, `pnpm lint`, then `pnpm spec --check` where a `spec` script exists |
   | A screen | One file, as [[the-tools|The Tools]] runs it | `pnpm typecheck`, `pnpm lint`, `pnpm build`, then `pnpm looks` where it has them |
   | A deploy | Its door runs them | Its door's own |

   When I name nothing, one file runs alone, as The Tools runs it, under `taskpolicy -c utility`. A gate runs under it too. A file its package keeps under another script, like `test:real`, takes that script's settings.
10. Across every session, a run starts while free memory and load allow it, as the project's own limit decides; within a session, one run at a time. Tests hash passwords at a cheap cost; real logins keep theirs.
11. Read the run's last lines whole: `# fail` and `# cancelled` both read 0. A file cut off at its time limit is cancelled, and still shows `# fail 0`.
12. A failed test stops there. A test that passes on its second run still failed. No failing test is set aside with an owner and an end date. No check of ours runs a test again by itself. A wide check alone runs a red again once. Its cause named, run that one test again alone, by its name, with `--test-name-pattern`. Green, run its file once.
13. A red in a file you never changed is a neighbour's, held as `.claude/rules/thinking.md` rules. Name it by file and line, apart from your own files' result.
14. At the end, pass your kind's gate once, as step 9's table names it.
15. Prove it in your report: each test's failing run, then its passing run, both quoted. A time or a count says its runs, as `thinking.md` rules.
16. Once pushed, GitHub's verdict is read as [[protocol-deploying|Deploying]] rules.

## The lessons

Nothing sits here.
