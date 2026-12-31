# 06 — Your first team

Launch a session, message it, end it, hand over, save, stop. Each step ran in my walk, with session 80 where yours is 02, and 81 where yours is 03.

## Launch a session

Type into session 02:

```
/session-launch one session: it writes today's date, from the date command, into date.txt at this project's root, then waits for my next message.
```

Session 03 opens in a pane below yours, and does it.

iTerm2's Python package came with 04's launch page: 20 MB, over the network, once per project. Whatever reads your panes first installs it: the launch page, a launch, or a session's Transcript tab on 1100.

On a launch page, drag any pane, including one already open. The moves apply only when you press Launch. Undo move takes back a planned move. The page may show Retry save, or "Launch could not be confirmed".

## Message it

```
/session-message 03 add a second line to date.txt that says: written by session 03.
```

It reaches 03 as if you had typed it there. If words of yours sit unsent in 03's prompt, the line waits, and goes by itself once they are gone.

On a session's Transcript tab, a copy block has Copy. A hand-off has Copy, Type and Send. "Send my verdicts on session 03's page." has Send answers to 03. A hand-off to paste a file into ChatGPT has Copy file.

## End it

```
/9-stop 03
```

A hook answers like this:

```
UserPromptSubmit operation blocked by hook: Session 03 successfully ended. Kept N files in <its report>.
```

03's process and pane are gone. Its files are kept in 02's report. What it wrote elsewhere stays.

A stop first commits the files its session wrote. `date.txt` is new at your project's root, so the answer lists it as left out: "Save the work", below.

02 never sees that answer: a hook gave it, not 02. If 02 later says 03 still runs, it is wrong.

## Hand over

```
/session-handover
```

A fresh session opens where 02's pane was. It shows another number, then takes 02. It reads what 02 saved. The old pane closes. In my walk, the seat took about thirteen seconds.

This is how a session goes on once its context runs full. A drive hands its sessions over by itself. Document 11 shows the slower way: prepare now, resume later.

## Save the work

```
/8-ship
```

It answers like this:

```
UserPromptSubmit operation blocked by hook: 3 paths successfully committed to main.
```

It commits on the branch your `.claude/project.json` names, `.claude/` included, minus what `.gitignore` refuses. Your own unsaved changes go in too. Its answer lists what it left out:

- A new file or folder at your project's root, until you add it by name.
- A file another running session wrote. That session's stop saves it.
- A file where gitleaks finds a secret.

It also takes each file its JavaScript or TypeScript code imports and git lacks, under "Taken too, as the saved code needs them:". If another running session still writes that file, nothing is saved, and the answer names it.

`date.txt` is new at the root. Add it, then ship again:

```
! git add date.txt
/8-ship
```

Type each line alone. Do the same once for each new root folder, like `code/` in 08.

`/8-ship push` also pushes, once gitleaks finds no secret in what it sends. It waits while another team still builds. `/8-ship push now` goes anyway. A project holding `code/checks/push-lint.ts` runs its lint lines too, and `.claude/tools/push-watch.py` then watches GitHub's checks.

## Stop

```
/9-stop
```

Typed bare, it goes through the session's model first. The model checks that nothing you asked for still holds the session, then stops it. `/9-stop now` stops at once, with no check.

The stop commits the files the session wrote. If one cannot be saved, a bare stop is refused, and says why. Then it ends the session's ports, deletes its folder, and closes its pane. The pane closes at once, so its answer shows only in the session's transcript. Its answer reads like this:

```
Session 02 successfully stopped. No port was running. Exiting.
```

What sat in its folder goes with it: its waves, its blurbs, its handover copies.

Each next document starts in a session at your project's root. Start one as in 03: `claude`, then `/0-session 02`.

## Unproven here

- `/session-launch`, `/session-message` and `/9-stop` by their new names. My walk ran their older names.
- `/8-ship push`. My walks had no remote.
- What a save leaves out, in a real session. Only its hook ran, in a scratch folder.
- The launch page moves, its Undo move and its two banners.
- The Transcript buttons.

## Check

- `date.txt` holds two lines.
- `git status` shows nothing to commit.
- `git log` shows your ship on top.
