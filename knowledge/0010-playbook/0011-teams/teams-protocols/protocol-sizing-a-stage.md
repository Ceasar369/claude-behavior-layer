# Protocol — Sizing A Stage

Up: [[teams-protocols-MOC|Protocols]]

When you place a plan's missions into stages, by what each needs.
Run by: `team-stages`.

## A stage that builds

Its missions are its areas, one each. Two pieces that write one file, or need each other's result, are one mission, with no seam between them. It takes `"checklist": true`, and its `files` are counted, with no ceiling. `needs.py check` refuses one without that mark.

## The steps, in order

Every step's skill is `team-stages`.

1. **Put each mission needing nothing in stage 1.** A later mission launches as [[the-stages|The Stages]] rules under Every plan runs by need.
2. **Hold back only what needs running code.** A mission needs another when it mends what that one breaks, tests it, or works on its output. A piece that missions reading, searching or testing share is settled in the plan: `team-stages` Step 5. What it passes on: `.claude/moments/writing.md`, "Writing for another reader".
3. **Sort two missions writing one file.** Both build, in one stage → one mission. In two stages → the later needs the earlier, with the result it uses, or the file and the function both rewrite. Both only read, search or test, each writing its own lines → neither needs the other: write their seam, as `team-stages` Step 5 says.
4. **Write my word as a need.** `team-stages` Step 7 rules it. My "hold" is no need: [[protocol-taking-the-drive|Taking The Drive]].
5. **Place each later mission as [[the-stages|The Stages]] rules.** Only steps 2, 3 and 4 hold it back. `needs.py check` refuses a later mission naming none: it moves up. A mission joining mid-drive too: its lead places it, whoever adds it.
6. **Fold checks that wait alike, and merge small missions in line, as `needs.py folds` prints them.** `python3 .claude/tools/needs.py folds NN` prints each fold: check missions naming the same missions, and waited on by the same ones. One mission takes each fold, a step per flow. A builder never folds with its own check, nor with its tester: its fresh eyes would go. Two missions of different protocols never merge. Work whose needs differ never folds: the later would hold the earlier. A flow whose check reads red leaves its fold, as a mission of its own. Two small missions in line merge into one session: the second waits on the first alone, and nothing else waits on the first. Missions that wait alike merge only when seats are short: merged, they run in turn.
7. **Read the longest chain and each stage's width, as [[the-stages|The Stages]] rules under "A plan is judged by its longest chain".** `python3 .claude/tools/needs.py chain NN` prints both. A stage that only reads, searches or tests is cut again while a cut shortens one or widens the other.
8. **Count each mission's files.** Search for every file it writes, its tests included, and count them as its `files`. One that only reads, searches or tests writes 40 at most: past it, cut it, or `needs.py check` refuses it. Their loads stay equal, as [[protocol-a-teams-stages|A Team's Stages]] rules: `needs.py chain` names each one past it.

## What reaches me

The plan, one line per stage, in chat and on your page. Under it, one line per pair kept apart, as its need: the mission that waits, the mission it needs, and the result it uses, the function both rewrite, or my word. Then its longest chain, in minutes, and each stage's width.

## A running plan, cut again

When I ask a drive to go faster, or to condense its team.

A plan is built fast in the first place, as above. Read what is launched first, and touch none of it: a launched mission keeps its words, its needs and its seat. Then place the rest by the steps above, which never cut an area being built. Mend its other red flags: too many tests and a wrong way of testing, by `team-mission` Step 3b; a ready mission not launched, which goes out.

What never changes: a mission's id. A need whose result is used. A builder's own check. What a flow does for a person, or for its data. The finish list. The whole test run on the team's push.
