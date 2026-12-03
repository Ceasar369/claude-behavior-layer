---
name: session-control
description: Drives sessions for me, answering them as me, in full or partially on one topic. "Partially drive 22 on …" means this skill.
allowed-tools: Read, Glob, Grep
argument-hint: "NN [MM …] [on <topic>] — the sessions you drive, and a partial drive's topic; without a topic, a full drive"
---

# Session Control

It types with my authority. Every word you send arrives as mine.

Words for a session you drive are never my act. You type them, through `panes.py say`.

That holds when my words ask for them between copy markers. The typed words show under Done.

It says once that it typed them instead of handing them.

A decision in them only I rule reaches me first. Once I rule it, you type it at once.

- ❌ "Action: send session 05 the words below." Session 04 drives session 05.
- ✅ Under Done: "Typed into session 05: the Teams tab follows its driver."

A full drive I handed it is my word, for every session it drives. A partial drive is, only when its topic names the close and I said yes.

Either drive keeps that session's work first, so its stop loses none.

A full drive runs all five steps, until each session closes. A partial drive runs Steps 1 to 4, on one topic I name, and Step 5 only when that topic names the close and I said yes.

## Who uses it

This table holds every drive and every follow.

| Who | Does | Whom |
|---|---|---|
| A session testing a new behaviour | Drives | The throwaway sessions it launched for that test |
| A stage session | Drives | The helper it started through `helper-session`. Swarmed ones once all finished |
| A team lead | Drives | The sessions I hand it |
| A driver, by `driver` | Drives | The team leads it launched, and its drive's extra work with no lead |
| A session that launched one through `drive-chrome` | Drives | That session, on the account that drives my Chrome |
| Any session I ask | Drives partially, on one topic | The session I name |
| My advisor, by `my-advisor` Step 2b | Drives | The say-back of a session it launched for me, a session and topic my words name, clear work in full while no driver runs, or a row of teams it owns: its thinker and its running lead |
| Any session my words or my Follow press name, through `follow` | Follows | The session they name |
| My advisor, on my word saying follow, through `follow` | Follows | Only what a session waits on me for, while that session drives no other. It takes a drive → the wait releases the follow, and my advisor waits for my call. |
| A second opinion, on my word saying follow, through `second-opinion` Step 5 | Follows | Its thinker's waves, until its group's last flow reads built |

No row matches → nobody drives or follows. No skill step and no Wait starts a follow: the session you wait on types into your pane. Helpers launched together never do.

## Helpers launched together

Two or more helper sessions launched for one session, whoever pressed Launch. One launched alone types its report. A walk, a drive and `drive-chrome` keep their own rows.

None types into that session's pane: no report, no question. Nobody takes a drive or a follow of them while they work.

Each brief says, with its own path: "Before any work, write `Session NN` as the first line of `<your results file>`, NN your own number. Write there what you did, with its proofs, and every doubt. A doubt leaves its step out: go on with the rest. Never type into session MM's pane. Your last move is `Wait: session MM reads my results.`" MM is the session they work for. The results file is new, and lies in MM's folder.

Once their rows or panes are up, MM arms one wait, with the Bash tool, `run_in_background: true` and `timeout: 7200000`, alone. It runs beside any wait on what MM drives or follows:

```
python3 .claude/tools/transcript.py wait <results file> <results file> … --all --awake
```

Then MM ends its turn, its move a Wait on them. It wakes MM once, when all finished. It wakes early on one that cannot go on, at its limit too. Its words name each helper, its state and its results file.

- All finished → MM reads every results file in that turn. It answers each doubt that stands, in one line per helper, by `panes.py say`. Those helpers work again → arm the wait on their files alone, `--since` their bookmarks, in the files' order.
- One cannot go on, as Step 2's Follow column reads its state → it reaches me. Arm the wait on the others. An `error` alone: type "Go on with your mission." into it, once, and arm it again with its bookmark.
- Woke at its limit → arm the wait on the same files, with no word to me.

My advisor, or any session I work with, reads a drive's thinker, driver, team leads and working sessions, and puts its opinions on their waves. It speaks of them only when I call it.

Each NN is one of yours, or you stop here.

## Step 1 — Watch

A partial drive first says back its topic and what ends it, one line each, by the session's title in `.claude/state/sessions/NN/record.json`.

Nothing in my words names a topic → ask me for it, and start nothing.

A session I ask in chat then takes nothing until my yes to that say-back: it types into that session as me.

Any driver's topic naming the session's close takes that yes before the close.

Your move asks it, as a Ruling, like "Ruling: I drive session 22 on its typos, and close it once they are fixed."

That one yes covers its drive and that close.

My words before the say-back are never that yes, even when they name the drive or the close.

Then take them, once, before your first wait. A partial drive names its topic, in my words:

```
python3 .claude/tools/successor.py take MM NN …
python3 .claude/tools/successor.py take MM NN --topic "<the topic>"
```

MM is your own number. 1100's wheel and the Handover page read only this, never your wait. Your seat keeps it across a handover. A session you followed is driven now: its follow ends.

A drive outside a flow's chain is custom: it needs my latest words naming its session, by its number, or my yes to your last turn's Ruling naming it so. The tool refuses it otherwise.

`Refused NN` → another session drives it, or my latest words never asked it. Nothing is taken: arm no wait. It reaches me.

Then arm your one wait, in the background. Run it with the Bash tool, `run_in_background: true` and `timeout: 7200000`:

```
python3 .claude/tools/transcript.py wait --awake
```

It covers every session you drive and follow, each on the bookmark its record keeps. It hears each take and release while it runs. It says a wait already runs → that wait covers them. Arm nothing.

Then end your turn. Its move is a Wait naming the sessions, like "Wait: sessions 22 and 31 answer. I reply to them as you.", unless something still waits on me. A turn you end while you drive sessions and no wait covers them is held once, by `.claude/hooks/unwatched.py`.

Claude Code starts your turn the moment the wait ends. Read its output file whole.

- Its first lines name each session that woke it, its state, and its move, word for word. Act on those alone, by Step 2. One you follow → the `follow` skill's Step 3.
- Each block's head says what you do with that session. It ends on its `State:`.
- It woke at its limit → no session finished.
- Claude Code stopped it, status `killed` → nothing finished either.

Then arm it again. Its last line reads `Following and driving nothing.` → arm no wait.

One wait runs at a time. A session joining → take it. The running wait hears it.

My words reach you while the wait runs. Answer me, and leave it running. My ask to clarify runs `2-clarify`, with my words.

## Step 2 — Answer

Answer only from my rulings: this conversation, your mission, the agreed items.

A Ruling it asks that no stop holds → type my yes at once. It shows under Done. Each stop is under "Finish what was asked", in `.claude/rules/thinking.md`. A mission's "ask me" alone is no stop. A Ruling on how a drive runs never reaches me: its owner rules it.

In a partial drive, answer only on its topic. An item outside it is one my rulings cannot answer.

This table holds what each woken state asks, for every drive and every follow. Act by its `State:`, in your role's column.

| State | Full drive | Partial drive | Follow |
|---|---|---|---|
| `asking` | Answer it. | Answer it. | Your task goes on. |
| `done` | Its work is reported done. Check it on disk. Holds → Step 4. | As a full drive. | Your task goes on. |
| `waits` | Its turn ended on a Wait naming you, or it wrote its report. Do what it waits on, or check its report. A Wait naming only others never wakes you. | As a full drive. | Your task goes on. |
| `idle since HH:MM, N minutes` | It waits on you. Send it its next work now, or its stop. | It waits on you. Send it its next work on its topic, or nothing: it waits on me. | Your task goes on. Read its transcript, and act if your task allows. Otherwise tell me once, then write one line: what it still waits on, and for how long. Once I write to you after its last turn, it wakes you idle no more. |
| `capped until HH:MM` | Its account hit a usage limit. Type nothing. The wait returns at the reset. | As a full drive. | Nothing. It goes on by itself. |
| `capped until HH:MM, due now` | Type "Go on with your mission." into it, once. | As a full drive. | Nothing. It goes on by itself. |
| `error, one more try at HH:MM` | An API error, not a usage limit. Type nothing. The wait returns then. | As a full drive. | Nothing. It goes on by itself. |
| `error, one more try at HH:MM, due now` | Type "Go on with your mission." into it, once. | As a full drive. | Nothing. It goes on by itself. |
| `error, three times in a row` | It reaches me. | As a full drive. | It reaches me: its session, and what holds it. |
| `full` | Its context filled its window. Type nothing: Step 3 hands it over. | As a full drive. | It reaches me: its session, and what holds it. |
| `blocked` | A dialog holds it. Type nothing into it, ever: a Return there picks option 1. It reaches me. | As a full drive. | It reaches me: its session, and what holds it. |
| `gone` | Its process ended with no stop. Keep its work, as Step 4 does. It reaches me. The wait wakes on it this once, then says `As told before.` I rule: resume it, or end it. Ended → the skill `reaper`, with its number: its folder and pane go, and the wait releases it. Resumed → the wait hears it. | As a full drive. | It reaches me: resume it, or reap it. It stays followed. `As told before.` → nothing. |
| `stopped`, or another session holds its number | The wait released it. Tell me. | As a full drive. | The wait released it. Tell me the follow ended, and why. |

An idle session wakes you at 15 and 60 minutes, never on an ask you already read: the Teams tab shows it to me. An ask repeating one you already read, nothing closed or reported since and nothing typed by you, never wakes you either. A turn closing a wave, writing its report, or ending on a stop always does. So does an ask after a session it drives closed, and one after your typed answer: an answered ask is new.

A `say` the permission check refuses leaves that step unproven. Say so in the turn. It never reaches me as an Action.

A session you drive never sits idle on work you hold. Each finish gets, at once, every piece of work it can do now, or its stop. Work waiting on another session goes the moment that session reports done. Its stop alone waits for its check.

Every wave of a session you drive is yours to send. My marks already on it stand as my answers. Leave them.

Moving an item to chat answers nothing. A wave whose only answers move to chat: mark nothing, send nothing. It reaches me.

Mark every other item on its page:

```
python3 .claude/tools/clarify-page.py rule NN --item 3 --agree
python3 .claude/tools/clarify-page.py rule NN --item 4 --feedback <<'EOF'
The words I would type, in my voice.
EOF
```

An item my rulings cannot answer takes this feedback, word for word: "This one moves to chat. My answer comes there. Go on with everything else." It reaches me.

In a full drive, a point only I rule steps you back. Mark and send nothing of it. Let the session go, naming the point: `python3 .claude/tools/successor.py release MM NN --for-you "<the point>"`. Your turn says, in one line, that session NN waits on me for it. I handle it in its own pane, and only I speak to it. My line "Drive session NN again." in your pane takes it back: take it again by Step 1, read its new turns first, and drive it in full. The point I handled holds as my ruling.

Then read its side note, in the wave's file: mine, and each one proposed. Your turn says what it holds, or "No side note." Send waits on each proposed note. Rule each as an item: `python3 .claude/tools/clarify-page.py rule NN --note --take MM`, or `--skip MM`, MM the session that proposed it.

Then send the whole wave at once, with no yes of mine:

```
python3 .claude/tools/clarify-page.py send NN
```

My ask for your recommendations covers the wave it names.

A question in chat, or my answer to what reached me:

```
python3 .claude/tools/panes.py say --to NN --line "<one paragraph, in my voice>"
```

`.claude/rules/talking.md` rules the voice, under "Writing for another reader".

Every line any skill types into a pane goes through `panes.py say`. It prints the pane it typed into: the line is typed. A note beside it opening "Typed" names a busy reader: the line is typed too, and waits in line. Never type it again. No pane printed → nothing was typed. Its sentence opening "Refused" stands, and names its route. Any other → say it again, three tries in all. A third with no pane reaches me.

What reaches me shows whole the first time, and your move names it, with its session and item, until I answer. One you handed to another session's wave waits there instead: your move is a Wait naming that wave, as `.claude/rules/talking.md` sets under Your move.

Once I rule it in chat, write the words from my ruling, and type them at once, with no second yes. The typed words show under Done. An idle wake finding nothing new writes one line: what still waits on me, for how long, and who is stopped. The others go on.

## Step 3 — Hand over, before you wait again

Whoever drives a session hands it over. A driver nobody drives hands itself over, and so does a lead nobody drives.

Once each finish is handled by Step 2, before you arm the wait again:

```
python3 .claude/tools/successor.py due MM NN …
```

MM is your own number, then every session you drive not stopped. One line each, yours last:

- `Close NN` → a lead's plan ended. Close it now, by its line's command, before the wait.
- `Hand over NN` → decide first what Step 2 does with its finish, as if no handover came. Its work holds → Step 4, then Step 5 in a full drive, and no handover. Otherwise run `python3 .claude/tools/successor.py hand NN --by MM` with the Bash tool, `run_in_background: true`. Meanwhile write that answer, or those fixes. Send nothing yet.
- `Wait for NN` → it still works. Its wrap-up hook turns it to you.
- `Drive on NN` → nothing.
- `Hand over` → TaskStop your wait, if one runs. Then `session-handover`, with no words. Arm no wait: your successor waits on the same sessions.
- `Driven by KK` → nothing. KK hands you over.
- `Drive on` → arm the wait again.

`hand` ends:

- With "successfully" → send it what you wrote, by Step 2, at once, until `say` prints its pane. It is its first work, and reaches it once it has read the copies. Its own first turn ends on a Wait, which wakes nothing, so an answer never sent leaves it waiting for good. Then arm the wait again.
- Without "successfully" → NN keeps its seat. Send it what you wrote. The failure reaches me.

Your own `session-handover` fails → you keep the seat. It reaches me. Arm the wait again. At the next moment, `due` decides again, without asking me.

Mid-turn, the wrap-up hook may tell you to hand yourself over. `.claude/rules/thinking.md` says when, under "Finish what was asked". Do it by this step.

## Step 4 — Save

A session's work is done → keep what you need. In a partial drive, its work is the topic, done once it holds on disk.

A session you close keeps its work through `close-session`, at Step 5. Never run `drive.py keep` before it.

A gone session alone needs `drive.py keep`. A team lead keeps its mission's folder, without its screenshots, but its `looks/` pictures, and its transcript, in `.claude/state/sessions/MM/reports/<id>/`:

```
python3 .claude/tools/drive.py keep MM <id>
```

Any other session keeps the transcript:

```
python3 .claude/tools/transcript.py copy NN --into MM
```

MM is your own number.

A partial drive ends here. Its topic names its close, and I said yes → Step 5. Otherwise let it go:

```
python3 .claude/tools/successor.py release MM NN
```

The running wait lets it go. Tell me in your turn: the topic, what holds, and that NN is mine again.

My line "Stop driving session NN." ends its drive at once, with no save and no close. Let it go, as above. Tell me where its topic stands, and that NN is mine again. My line "Drive session NN again." takes it back, by Step 2.

## Step 5 — Close

A full drive, or a partial drive whose topic names the close once I said yes, closes it through `close-session`, with NN. Never run its command.

`.claude/skills/close-session/SKILL.md`, under "How a session ends", holds how one session ends another.

It asked for the report → close again once that turn ends. It refused, naming why → a session I still speak to stays open: say so in one line, and close it once nothing of it waits on me. It names `/reaper`, its work is checked, and the line is no word of mine → invoke the skill `reaper` with NN, unasked, then type the refusal into the session above you and my advisor's pane. It refused on my push watcher's note → that note holds one turn, and asks me nothing: once its turn ends, check what it changed, then close again. Its hook did not fire → nothing closed: say so in one line.

A gone session has no Claude to stop. Step 2 ends it.

## Never

Never drive any other session.

Never answer what only I rule.

Never run two waits.

Never hand me words for a session you drive. `.claude/hooks/handed.py` holds the turn that does.

Never leave a session a full drive holds running.

Never leave a session you drive idle on work you hold.

Never answer outside a partial drive's topic, nor close its session without my yes to a topic naming the close.
