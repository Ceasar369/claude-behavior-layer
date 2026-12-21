# Helpers launched together

`team-drive`'s "Helpers launched together" reads this file. `protocol-swarming.md` rules the swarm.

Two or more helper sessions launched for one session, whoever pressed Launch. One launched alone files its report and stops itself, as `session-helper` Step 2 briefs it. A drive and `session-chrome` keep their own rows.

Each brief says, with its own path: "Before any work, write `Session NN` as the first line of `<your results file>`, NN your own number. Write there what you did, with its proofs, and every doubt. A doubt leaves its step out: go on with the rest. Never type into session MM's pane. Your last move is `Wait: session MM reads my results.`" MM is the session they work for. The results file is new, and lies in MM's folder.

Once their rows or panes are up, MM arms one wait, with the Bash tool, `run_in_background: true` and `timeout: 7200000`, alone. It runs beside any wait on what MM drives or watches:

```
python3 .claude/tools/transcript.py wait <results file> <results file> … --all --awake
```

Then MM ends its turn, its move a Wait on them. It wakes MM once all finished, early on one that cannot go on, and at its limit.

- All finished → MM reads every results file in that turn. It answers each doubt that stands, in one line per helper, by `panes.py say`. Those helpers work again → arm the wait on their files alone, `--since` their bookmarks, in the files' order. Every other is judged: MM closes it in that turn, through `9-stop`.
- One cannot go on, as Step 4's table reads its state → it reaches me. Arm the wait on the others. An `error` alone: type "Go on with your mission." into it, once, and arm it again with its bookmark.
- Woke at its limit → arm the wait on the same files, with no word to me.
