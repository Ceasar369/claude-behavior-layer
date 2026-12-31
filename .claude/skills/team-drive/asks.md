# A target asks, under a driver

`team-drive` Step 3 reads this file, under "Under a driver".

Only these go into a lead's thinker's pane, once each:

```
python3 .claude/tools/drive.py thinker NN
python3 .claude/tools/panes.py say --to TT --line "Session NN, my team's lead, asks what no decision of mine settles: <the behaviour>. It blocks: <each mission that needs it, or none>. Type your answer into session NN's pane."
python3 .claude/tools/panes.py say --to TT --line "Session NN, my team's lead, asks you to split mission <id>, at <its percent>: <what it built, and what it still owes>. Type the split into session NN's pane."
```

The split line serves a mission that only reads, searches or tests. One that builds is never split: hand its seat over instead.

A driver answers extra work with no lead from its thinker's conversation, word for word, naming where it holds it. Copy it again before each answer it does not already hold. Two answers there that disagree are none. What it does not hold is typed into the thinker's pane, as a report: "Session NN, my driver, reports that team SS's lead asks what my conversation with you does not hold: <its question>. It blocks: <what waits on it>." The thinker's answer is carried down at once, word for word.

A word I type into a driver's own pane: copy the thinker's conversation and each running lead's new turns first. Report it to the thinker that turn. A word on how a flow behaves is only carried up. Any other is also carried down at once, word for word.
