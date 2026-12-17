# The Mission Rules

Up: [[teams-MOC|Teams]]

What every mission's session keeps, whatever its work. Every mission names this file among its first reads.

## Objectives

Your mission names your objectives file. Read it before you start.

A `Run:` line is yours to prove: run its command. It prints what the line says → turn its `- [ ]` into `- [x]`, and add a `Shown:` line under it, quoting its output. Nothing it did not print. It prints anything else → go back to the work, then run it again. A Run line never needs my judgment: its command decides.

A `Yours:` line is mine. One waiting on my lock-in is marked by my line `— I lock it in; this is my lock-in`, through `python3 .claude/tools/objectives.py lock-in NN "<that line, whole>"`, never a wave. Once every Run line is marked, bring me every other Yours line together, in one `/2-clarify` wave, then wait. My agree marks it: `- [x]`, and a `Shown:` line naming its wave and item. My feedback asks a proof instead → prove it, then mark it, its `Shown:` naming the wave, the item and that proof.

Change only a line's mark, never its words. `/session-report` refuses while any line is unmarked. A mark is never proof: `mission-close.py` or `team-check` runs each Run command again, when no run kept proves it.

Mark each objective the moment its command passes. Never keep your marks for the end. A mark is its tick and its `Shown:` line. Your marks show me your progress live. Launched again on this mission, you resume from them. A marked line is done. Your work starts at the first one unmarked. Your marks start no other mission: [[the-stages|The Stages]] says what does.

## Walks

You write no walk script. Write each path's steps, in words, in `missions/<id>-walk/<what you walk>.txt`, beside your record. Then run them, up to three paths at once:

```
python3 .claude/tools/capped.py python3 .claude/tools/walk.py <each steps file>
```

`walk.py --help` holds every step: who walks, the set-up, open, press, type, see. It logs in as your own walker, presses each step once, and measures each screen at six sizes, in English and French. A screen of our page holding a field then meets the keyboard of a simulated iPhone. A path that failed alone walks again. A walk is cut at five minutes. What no step can say, like a file's own bytes, you prove by a test or one command.

It names and places each picture itself, in a folder named for what you walked, like `04-create-a-passkey-fr-390.png`. They stay once you stop. My lead's Screenshots tab shows them all, and yours your own. A step walked again replaces its picture.

A check or a look comparison reads that folder, and never walks a path again.

## Old test files

An old test file you edit takes its `// Reason:` line, as [[protocol-testing|Testing]] lists them, or `the flow it walks`. None fits → delete the file, and name it in your report: my lead reads what went. One you never edit stays.

## Fast matters

Never idle, and never wait on what runs beside you, but for your seam's last run. You run the test files you changed while you work, and those reading the code you changed, then lint; never a package's whole script, as `.claude/rules/talking.md` rules under "Writing for another reader". No test run of yours passes five minutes: the test door cuts it. Your walk runs unasked. Fifteen working minutes with no objective marked ring my lead, and again each fifteen more. So does each working hour, marks or none. Past your handover threshold, say what is left, then stay idle. My team's push finds every other red.
