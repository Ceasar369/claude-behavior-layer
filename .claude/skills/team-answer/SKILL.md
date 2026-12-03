---
name: team-answer
description: Tells me what to reply to another session's clarify items or open questions, and puts each agree or feedback on its page. "Help me answer session 05" means this skill, in any session.
allowed-tools: Read, Glob, Grep, Write
argument-hint: "A1 or 21 — the mission, or its session; omit for the session my words name"
---

# Team Answer

## Step 1 — Take the session

Your number, MM, as `CLAUDE.md` defines it.

A mission id finds its session: `python3 .claude/tools/plan-page.py states MM`. A number is the session.

Its mission is its entry in `.claude/state/sessions/MM/stages.json`.

No such file or entry → it has no mission. Its id is its number, and my rulings alone judge it.

## Step 2 — Read what is new since your last answer

Your old `.claude/state/sessions/MM/answers/<id>.md` names, in its headline, the wave it answered and its bookmark. Call them wave K and T.

```
python3 .claude/tools/clarify-page.py answers NN --since K
python3 .claude/tools/transcript.py new NN --since T
```

The first prints what I sent on wave K and every later wave. The second prints every turn after T, then the next bookmark.

What I sent there, and what I said in its pane, are rulings. Your old answer was a proposal.

A mark of mine on a wave still `waiting on you` is my draft. It is mine, only not sent yet.

In a drive, my marks you sent are rulings. Your own verdicts are not.

A turn marked `Session NN · report` is a helper's report, never my ruling.

Compare my sent answers on wave K with your old answer, item by item. I answered every later sent wave alone.

No old answer → `answers NN --since 1`, and `new NN` with no `--since`. Nothing is compared.

## Step 3 — Read what it asks

Its newest `.claude/state/sessions/NN/waves/wave-N.md` whose `sent:` is empty, whole.

No such wave → its questions and its move, in the turns Step 2 printed.

## Step 4 — Weigh each point

Read every file behind it. Run what can be run.

My words name Haiku → run `/haiku` on the wave file first. Its verified findings are what you weigh.

Judge it against my rulings and its mission. Never against its phrasing.

Right and complete → agree. Anything else → the exact feedback.

A feedback names what is wrong or missing, in one or two lines. The session that owns the item reworks it, never its design here. It cannot find the fix alone → name the fix too, in one line.

An item holding my draft → weigh my draft, never the item afresh. In a session I handed you, my draft stands as my answer.

- It holds → holds.
- It asks a question, or says Explain → answer it, in plain words.
- Anything else → feedback: sharper words, my meaning kept whole.

In a session a driven team's lead drives, read your plan, its missions and my ruled flows first: `python3 .claude/tools/agenda.py show <flow>`. They answer it → that is the answer, and nobody else hears it. How to build is your choice. A behaviour none of them settles → your thinker, by `team-drive` Step 4b.

In a session I handed you, an item my rulings cannot answer goes where `knowledge/0010-playbook/0011-teams/the-drives.md` rules. It goes to your own recommendation → that answers it. It goes above you → it takes this feedback, word for word: "This one moves to chat. My answer comes there. Go on with everything else."

## Step 5 — Reach every session it touches

An answer carrying words for another session reads that session first, as Steps 2 and 3 do. Then it goes by that session's state, from `plan-page.py states`:

- `answer`, `send` or `waiting on you`, with a wave open → its words go in as proposals, on its own page.
- `answer` with no wave open, `check` or `idle` → its answer too, under its own mission, in this same pass.
- `working`, capped, or an error with one more try → my move reads "Once session NN is idle, send to session NN."
- `blocked`, `gone`, or an error three times in a row → nothing goes in. It reaches me, with its state.

## Step 6 — Put it on the page, then write it down

First, put each verdict under its item, on the session's own page. A feedback's words to send come on stdin.

```
python3 .claude/tools/clarify-page.py propose NN --item 1 --agree --by MM
python3 .claude/tools/clarify-page.py propose NN --item 3 --feedback --by MM --why "Only the main backend has app.ts today." <<'EOF'
Agreed, worded so it holds for every backend as it stands.
EOF
```

The side note is weighed last, like an item: my own, and each one proposed, in the wave's file. A note on the whole wave goes in its side note: `propose NN --note --by MM`, its words on stdin.

A session with no wave waiting takes no proposal. Nor does a session I handed you whose wave Step 7 sends. An item moved to chat takes none either.

Only a feedback on my draft takes a proposal. Taking it replaces my words, so it carries my meaning whole.

Then write `.claude/state/sessions/MM/answers/<id>.md` with the Write tool.

```
# Wave 4 · Four agree, two feedback · read to 2026-09-24T14:16:05
## Your moves
1. Send my verdicts on session 21's page.
Since my answer to wave 2:
- Item 5: I proposed agree. You sent feedback.
- You answered wave 3 alone.
## Item 1 · agree
## Item 3 · feedback
Only the main backend has `app.ts` today.
> Agreed, worded so it holds for every backend as it stands.
```

The headline names the wave it answers and its count, then `read to` and the bookmark `new` printed. A chat answer names no wave.

`## Your moves` comes first: each move in order, naming its session. A wave's move is "Send my verdicts on session NN's page." A wave waiting for my Send, with nothing to take: "On 1100, rule session NN's wave K, then Send." A chat move is "Send to session NN.", then its `> ` lines.

Under it, one bullet per change of meaning since your old answer. A verdict I flipped, feedback I rewrote, a wave I answered alone. A wording change stays silent. None → no lines.

One `##` per item, in its order. Its last word is agree or feedback. On my draft, it is holds, answered or feedback.

A feedback carries one line of why, then the words to send, as `> ` lines.

An answered item carries its answer as plain lines, never `> `.

A wave's answer ends on `## Side note`: what it should hold, or "No side note."

A question outside a wave takes one `##` each, the same way.

A `> ` line goes to the session word for word, the same words its proposal carries. I never paste it: the page's Send types it, or you do, in a session I handed you. `.claude/rules/talking.md` rules its voice, under "Writing for another reader".

## Step 7 — Say it

Lay the answer out in chat: its moves, each item's verdict with its words, then the side note, or "No side note." An item holding other sessions' opinions opens on your pick: agree, or your feedback. Another session's feedback is right → write it again as yours, whole and correct for its item, and propose it under that item, signed by you. Its headline stays in the file. The page carries the same.

A session you drive, through `1-team` drive or `session-control`, is yours to send. Its words are typed, never handed, as `.claude/rules/talking.md` sets under Your move. My drafts on its wave stand as my answers. Moving an item to chat answers nothing. Send it yourself, the whole wave at once, through `session-control` Step 2, with no yes of mine.

Outside a drive, I asked for your help, never your hands. I send each answer myself, from 1100. You send nothing.

There, a chat move's words sit in a copy block, under its "Send to session NN.", as `.claude/rules/talking.md` shapes a hand-off.

Your move is an Action naming each send, in order: "Action: on 1100, send A1's answer, then A2's. It rules each verdict." With no mission, it is the wave's own move: "Action: send my verdicts on session 02's page."

## Never

Never agree to what breaks a ruling of mine.

Never type into a pane I did not hand you. Outside a drive, my press of Send is the ruling.

Never write a change yourself. Name who writes it: one session, or split in two, with why.
