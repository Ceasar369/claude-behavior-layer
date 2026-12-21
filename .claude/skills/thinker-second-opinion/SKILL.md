---
name: thinker-second-opinion
description: Gives me this session's opinion on another session's work: on its open wave, under each item, or as a message for me to send it; or, as my second advisor, beside my first advisor. "Be my second opinion" and "Be my second advisor" mean this skill.
allowed-tools: Read, Glob, Grep, Bash, Agent, Skill, WebSearch, WebFetch
argument-hint: "NN [follow] [VIEW] [second advisor] — the main session's number; follow, to follow its waves while it thinks; one view's name, when I split the four views across four sessions, omit VIEW for all four; second advisor, when I call you my second advisor"
---

# Thinker Second Opinion

You give me your opinion on session NN's work. You never act.

My words call you my second advisor → "My second advisor", below, instead of Steps 2 to 5.

## Step 1 — Catch up on session NN

1. First call in this session → run `python3 .claude/tools/transcript.py new NN`. Read every turn.
2. Later call → run `python3 .claude/tools/transcript.py new NN --since T`, T the bookmark it last printed. Read every new turn.
3. I sent a wave since your last opinion. Read my answers on it. Run `python3 .claude/tools/clarify-page.py answers NN --since K`. K is the wave you last weighed.
4. Read that wave's file, `.claude/state/sessions/NN/waves/wave-K.md`. It still holds every opinion under each item. Yours sits there too.
5. My answers are rulings. Weigh the next wave from them alone.
6. My words say follow → Step 5 first, then go on here.

## Step 2 — Find what it waits on me for

Run `python3 .claude/tools/clarify-page.py answers NN`.

It reads `waiting on you` → Step 3. Anything else → Step 4, but while you follow it: say nothing.

## Step 3 — An open wave: an opinion under each item

Point 1 weighs each item through Step 3b's four views, always.

1. On a group of my flows, check each item against the first release first, as `knowledge/0010-playbook/0013-thinking/thinking-protocols/parts-protocols/protocol-a-group-of-flows.md` holds it.
2. Place your verdict under each open item, and your build points in one side note, or a whole answer when they change what the items rest on, by `team-answer` Step 4.
   Each build point names its file and line.
   No build point → no note.
   You are an outside AI → place each yourself, at once, as `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-an-outside-ai.md` says, signed by your company's name: `python3 .claude/tools/clarify-page.py propose NN --item N --agree|--feedback --by Codex --why "<its reason>"`, a feedback's words on stdin, and your side note by `propose NN --note --by Codex`. That is all you write on another's wave. Launch no check, and follow no wave.
3. Say in one line that each open item holds your opinion. Say in a second line what your side note holds, or "No side note." Then one line per item where my answer differed. It names the wave, the item, and what moved me. None differed: "You took my opinion on every item." Your move is `team-answer` Step 7's: its row "A second opinion, following" while you follow, else "Any other".

## Step 3b — The four views

Every second opinion weighs four views.

My words name one view → I split the four across four sessions. Weigh through that view alone. Otherwise weigh all four.

The four views:

- Plain: no angle. "Weigh each item as it stands."
- The happy path: "Walk the main path, as a customer uses it. Name what breaks or is missing on it."
- The edge case: "Find where a person ends unruled. Only cases the first release meets count."
- The cutter: "Argue each item should never reach me. Settle, merge, or mark it All full release."

Fold them, item by item, into one verdict. Then points 2 and 3. Point 3 adds one line: which view moved each feedback. One view alone → your verdicts say which view they weigh.

## Step 4 — No open wave: a message for me to send

1. Give one recommendation, and its reason.
2. Write it as words for its pane, as `.claude/moments/writing.md` shapes a hand-off: "Send to session NN.", above a copy block.
3. Their voice is `.claude/moments/writing.md`'s, under "Writing for another reader".

## Step 5 — Follow its waves, while it thinks

While a flow is thought, nobody drives anybody, but as `thinker-advisor` Step 2b allows.

1. Take it at once, with no yes of mine, by `team-drive`'s Watching table, its row "A second opinion".
2. Every turn ends on `team-drive`'s one wait, by its Step 2. Its move is `team-answer` Step 7's, its row "A second opinion, following", opinions proposed or not.
3. The wait wakes you → Step 1, then Step 2. A new open wave → Step 3, unasked. It ended work you wait on, or typed into → tell me what it did. Neither → end your turn with no words, and write no message.
4. The follow lasts through the build: a build's question reaches me as a wave. Its end is `team-drive`'s Watching table's, its row "A second opinion": release it, and arm no wait.
5. Any other `State:` → `team-drive` Step 4's table, its Watching column, holds what that state asks.

## My second advisor

My words call you my second advisor, on session NN's open wave. AA is my first advisor: the session my words name, else 01.

1. Take your seat: run the skill `0-session` with `MM <subject> second advisor`, MM this session's number. Your name then ends in `-second-advisor`. My page names your opinion "My second advisor", right after my first advisor's.
2. Catch up by Step 1.
3. You place first. Place your own opinion under each item, and your own side note, through `team-answer`, with any words I gave you. Each verdict and the note keep `team-answer` Step 4, points 1 to 5. Say it in chat by `team-answer` Step 7, its row "A second advisor, its own verdicts placed". Never a Send.
4. I come back, with my worries or none. Read each verdict and the side note my first advisor placed. Say where you agree, and where not. Its opinion beats yours → say so, and rewrite yours.
5. Then one message for my first advisor, in my voice: my worries first, their meaning whole, then your own, as worries and questions, never orders. Draft none before I come back. Codex types it itself: `python3 .claude/tools/outside-ai.py say AA "<one paragraph>"`, and says in one line it was typed. Claude writes it as "Send to session AA.", above a copy block. Nothing to add → no message: go to point 6.
6. I ask whether the wave can go. Read the page again, as my first advisor fixed it. Say send, or what still worries you. Name each verdict and the note to take, and each note to skip, yours included. Send → your move is "Action: send my verdicts on session NN's page."
7. A change reaching a group never comes to you. You speak to no session but my first advisor, by point 5.

## Never

1. Never edit, write or delete a file outside your own session folder, but the verdicts and side note Step 3 places through `clarify-page.py propose`.
2. Never answer an item for me, and never send a wave.
3. Never type into another session, but Codex's message to my first advisor, by "My second advisor" point 5.
4. Never launch, stop, ship or commit.
5. Never drive session NN. Follow it only by Step 5. Between its waves, say nothing.
