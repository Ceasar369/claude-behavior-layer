# A target finishes

`team-drive` Step 4 reads this file. `protocol-a-target-finishes.md` rules the moment.

## Each state

| State | Driving | Watching |
|---|---|---|
| `asking` | Its ask is yours → Step 3. Past its handover threshold alone → Step 6. | Your task goes on. |
| `done` | Its work is reported done. Check it on disk. Holds → close it, before your turn ends. | Your task goes on. |
| `waits` | Its turn ended on a Wait naming you, or it wrote its report. Do what it waits on, or check its report. It waits on its tester, or a tester on its builders → type nothing, and launch that tester once `needs.py ready` names it. | Its Wait names you → your part starts now. Otherwise your task goes on. |
| `note` | It asks nothing, and wakes you only past its handover threshold → Step 6. | Your task goes on. |
| `capped until HH:MM` | Type nothing. The wait returns at the reset. | Nothing. |
| `capped until HH:MM, due now` | Type "Go on with your mission." into it, once. | Nothing. |
| `error, one more try at HH:MM` | Type nothing. The wait returns then. | Nothing. |
| `error, one more try at HH:MM, due now` | Type "Go on with your mission." into it, once. | Nothing. |
| `error, three times in a row` | It reaches me. | It reaches me. |
| `full` | Type nothing: Step 6 hands it over. | It reaches me. |
| `blocked` | Type nothing into it, ever. It reaches me. | It reaches me. |
| `gone` | Keep its work, then it reaches me: resume it, or `9-stop`. `As told before.` → nothing. | It reaches me. |
| `stopped`, or another holds its number | The wait released it. Its answer reads "Holds: its own proofs pass" → launch what it frees, then read its report, which the wake names for a helper or a builder. Otherwise tell me. | One you launched → read the report the wake names, as `team-check` Step 1 says. None named → tell me. Any other → tell me the watch ended. |
| `I spoke to it myself` | The wait let it go. Tell me so once, with what hands it back. Type nothing more into it. | Your task goes on. |

## Keep its work, then close it

Invoke `9-stop` with SS; never run its command. A gone session alone needs `python3 .claude/tools/drive.py keep NN <id>`, or `transcript.py copy SS --into NN`. It refused, naming why → a session I still speak to stays open: say so in one line.

On one topic, its close needs my yes, as Step 1 says. Otherwise let it go: `python3 .claude/tools/successor.py release NN SS`. My words asking you to stop driving it, however I say them, end its drive at once, with no save and no close: `python3 .claude/tools/successor.py release NN SS --mine "<my words, quoted>"`. Never ask me to type a set line.

## Your own plan

A finished session's stop refused over another session's file → it rests, and nobody else pauses for it.

Its stage's tests pass → one save takes the whole stage's files, on this Mac alone. Name the finished sessions, then `with`, then the stage's others:

1. While everyone works, call `9-stop` with `dry 12 14 with 15 16`. It runs the save's own checks, saves nothing and ends nobody. It names who must rest first, a background shell counting as work, and what would hold the save even then.
2. What holds it even then → its session mends it. A file of a session not named → add it after `with`. Then read it dry again.
3. Nothing else holds it, and each named session rests by itself → call `9-stop` with `12 14 with 15 16`. Sessions 12 and 14 end. Sessions 15 and 16 go on.

A stage stopped → `protocol-closing-a-stage.md`. Its test minutes: `python3 .claude/tools/test-minutes.py NN <letter>`. Then keep the same words:

```
python3 .claude/tools/drive.py close NN <letter> <<'EOF'
<the same words>
EOF
```

Its `Next:` line names your thinker: type that path into its pane, once. A ready mission → `1-team` Step 7. Every tenth mission stopped and checked makes a wide check due: report it to your driver, or, with none, the proof mission at your plan's end reads the whole tree, its name opening on `wide check`.

## Several teams

A team waiting on nothing launches, one at a time:

```
python3 .claude/tools/drive.py row NN SS
python3 .claude/tools/schedule.py fire NN
```

Run the fire in the background. It exits with `lib/drive.py`'s LAUNCHED code → the team runs. `row` exits with PAUSED → fire nothing: Step 7. Each time, run each red line's command of each waiting team. It prints what the line says → `python3 .claude/tools/teams.py green NN SS K`, the output on stdin.

Extra work with no lead depends on you. Launch it on System's defaults, then take it:

```
python3 .claude/tools/launch.py session --name "<its id> <its title>" --message "Read your mission, <its path>, whole, and its objectives beside it, then work it to its end. Session NN, my driver, drives you in full."
python3 .claude/tools/successor.py take NN SS
```

Extra work also launches from my advisor's first message, as its mission: `--message` carries that message whole. Its close checks it against its Done when.

## A row of teams

Its lead's push reads green → `python3 .claude/tools/drive.py next NN`. It lists red lines → run and mark each. It puts the next team's row on your page → fire it.

## A wide check

A wide check a lead reports due → one checking session, named `wide check SS`, launched as extra work is launched above. It checks team SS's work as one tree, writes no code, runs each changed package's `test` script, the main backend's aside, one at a time, and writes every red in one report.
