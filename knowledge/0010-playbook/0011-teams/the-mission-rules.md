# The Mission Rules

Up: [[teams-MOC|Teams]]

What every mission's session keeps, whatever its work. Every mission names this file among its first reads, but [[protocol-a-thinking-mission|A Thinking Mission]], which holds its own.

## Objectives

Your mission names your objectives file. Read it before you start.

A `Run:` line is yours to prove: run its command. It prints what the line says → turn its `- [ ]` into `- [x]`, and add a `Shown:` line under it, quoting its output. Nothing it did not print. It prints anything else → go back to the work, then run it again. A Run line never needs my judgment: its command decides.

A `Yours:` line is mine. One waiting on my lock-in is marked by my line `— I lock it in; this is my lock-in`, through `python3 .claude/tools/objectives.py lock-in NN "<that line, whole>"`, never a wave. Once every Run line is marked, bring me every other Yours line in one `/2-clarify` wave on the mission's result, then wait. My agree marks it: `- [x]`, and a `Shown:` line naming its wave and item. My feedback asks a proof instead → prove it, then mark it, its `Shown:` naming the wave, the item and that proof.

A mission its plan marks `checklist` builds one whole area. Its objectives file is its checklist: it adds its own lines under mine, and changes its own alone, as `coder-checklist` says. Its first open line is the first of its own.

Change only a line's mark, never its words, but your own lines on a checklist. `mission-close.py` refuses while any line is unmarked. A mark is never proof: it or `team-check` runs each Run command again, when no run kept proves it.

Mark each objective the moment its command passes. Never keep your marks for the end. A mark is its tick and its `Shown:` line. Your marks show me your progress live. Launched again on this mission, you resume from them. A marked line is done. Your work starts at the first one unmarked. Your marks start no other mission: [[the-stages|The Stages]] says what does.

## Your protocol

Your mission names one of [[mission-protocols-MOC|Mission Protocols]]: what your kind of work reads, proves and never touches. Read that one, and no other. A `checklist` mission also reads another's, for each line of that kind. An almanac drawing reading red while code moves is left: the redraw mends it.

A mission naming none keeps the older way. It has no tester. It writes each path's steps as [[protocol-a-screens-mission|A Screens Mission]] says, then walks them itself, as [[protocol-a-screen-check|A Screen Check]] does. It runs the tests [[protocol-testing|Testing]]'s step 4 names, then lint.

## Your tester

Your mission names it, when you have one. You stay open until it is green, waiting for no neighbour.

1. Every objective marked → end your turn on "Wait: mission <its id> tests my stage. Session <your lead's number>, my lead, launches it."
2. It types what failed in your code → mend it. Then type back, and end on the same Wait: `python3 .claude/tools/panes.py say --to <its number> --line "Session <yours> reports: mended, in <each file>."`
3. It types that you are green → close, as your mission's Report says.

It reads twice, never a third time: the whole work, then the repairs alone. Each fault it proves joins your list, but one older than your mission.

## A fault older than your mission

It never holds your finish. Write it in your `findings.md`, with its proof, then end. Your lead launches its own mission at once.

A fault your mission made still holds your end. So does an older one that makes your new work itself fail.

## Old test files

An old test file you edit takes its `// Reason:` line, as [[protocol-testing|Testing]] lists them, or `the flow it walks`. None fits → delete the file, and name it in your findings: my lead reads what went. One you never edit stays.

## Fast matters

Never idle, and never wait on what runs beside you. You run what your protocol says you prove, and nothing more; never a package's whole script, as `.claude/moments/writing.md` rules under "Writing for another reader". No test run of yours passes five minutes: the test door cuts it. Fifteen working minutes with no objective marked ring my lead, and again each fifteen more. So does your mission's first hour, handovers and waits on other sessions included, then each thirty minutes more. Past your handover threshold, say what is left, then stay idle. My team's push finds every other red.
