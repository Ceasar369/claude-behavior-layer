---
name: prototype-generation
description: Turns my words into a prototype's next generation, and builds it.
allowed-tools: Skill, Read, Glob, Grep, Write, Edit, Agent, Bash
argument-hint: "my words — a new subject, or feedback on this session's prototype · glance, compare or full sets its level; omitted, one variation · then: — where a wave returns · omit after Send, to fold my answers"
---

# Prototype Generation

Whoever draws reads three things before drawing: its brief, `knowledge/0010-playbook/0014-prototyping/prototyping-protocols/protocol-the-prototyping-recipe.md`, called the recipe below, and the page it changes. Nothing else, unless its check fails on it.

Each direction opens with what its variation shows. Then it says how the variation answers the unknowns.

A direction naming numbered things says which they are, looks or sections, and names each group's looks.

## Step 1 — Know my subject

Your number, as `CLAUDE.md` defines it. Run `python3 .claude/tools/prototype.py status NN`, and act on what it prints by the table in `.claude/skills/4-prototype/SKILL.md` Step 1.

The recipe's step 1 says how many variations a round holds.

## Step 2 — Know which round this is

`python3 .claude/tools/clarify-page.py answers NN` says `sent` → fold it through `clarify-items`.

- A new round opens → stop.
- Every item settled → the unknowns and the variations I confirmed are the round. Go to Step 5.

A subject → Step 4. None → Step 3.

## Step 3 — Start a subject

Name the subject in one to three words, kebab-case, unused in `code/prototypes/`.

My words name one part, like a button → `python3 .claude/tools/prototype.py start NN <subject> <its file> --who "Team member" --looks "Outline, Solid"`. It writes generation 1's drawing and record, and prints the part, its look and its rules: read nothing else. Say the round in one line, as Step 5 words it. Each look is drawn in its file by Step 8, the record left as it is. Steps 6, 7 and 10 are done.

My words or its mission name a locked subject → run `python3 .claude/tools/prototype.py copy NN <locked> <subject>`. The winner, whole, becomes its g1/v1, held by you. Go to Step 4, with my words.

My words name a screen or a flow already built → the recipe's step 2 says how each kind shows the real thing. Generation 1 is its first view, whatever the level. One variation, v1, from none, direction "As built", `changed` empty, written by you. Nothing is asked first: my unknowns come once I see it. Go to Step 5.

Otherwise, my words say full → invoke `clarify-items`, with the `then:` line I was given. Its items: my unknowns, each one question, then generation 1's variations, each with its direction. Stop. Nothing is built before I confirm them.

They do not → my words are the round. Turn them into generation 1's variations, each with its direction. Go to Step 5.

## Step 4 — Take my feedback

Read the subject's newest `code/prototypes/<subject>/g<N>.json`.

Turn my words into the next round: each new variation, its direction, and the variation it grows from, as `1/v3`, or none.

One round may take variations from several sources.

My words pick looks in groups, like `g1/v1 · A: look 1 · B: look 4` → the new variation keeps each look I picked, as a look with no group.

A word you cannot place → ask me one line, and stop. Never guess a direction.

## Step 5 — Say the round

Size it first: an unknown resting on another's answer waits.

Say it in chat, in one line opening "G<N>'s round:", naming each variation's direction and source, each unknown it asks, and whose walk, when several walk.

A second line opens "Waits:", naming each unknown left for a later round, and the one it rests on. None waits → no second line.

A flow with a generation already → `python3 .claude/tools/prototype.py size <subject>` prints each person's counts. The walked person's line follows.

My words ask more than one prototype holds → say so on the next line, with the breakdown you suggest. A big flow's breakdown is its happy path first. Then build the round, sized: my words decide.

## Step 6 — Number the generation

Run `python3 .claude/tools/prototype.py claim <subject>`. It prints the generation's number, taken for you alone. The first is 1.

Its variations are `v1`, `v2`, …

## Step 7 — Name what it builds on

Each source is a file, `code/prototypes/src/routes/<subject>/g<N>/v<M>.tsx`, or the real page. It is the page the round changes.

Neither the page nor my words hold a look the round needs → it comes to me as a `clarify-items` item, and the build waits for my answer.

## Step 8 — Hand out each variation

My words reached you to draw, or you drew the last round → draw it yourself, by the recipe. No brief is written: my words are yours.

Otherwise, unsaid → one Codex session draws the whole round, then checks it. Write Step 10's record first: its check reads it. You hand it out by `brief.md`, beside this file, `knowledge/0010-playbook/0014-prototyping/prototyping-protocols/protocol-prototype-levels.md` and `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-an-outside-ai.md`. No drawer opens these three.

My words say "with Claude" → one variation is yours to draw, by the recipe. Above it, launch one `general-purpose` agent per variation, on Sonnet or the model my words name, within `.claude/moments/thinking.md`'s "Four helpers at once". Add `effort` only when my words name one.

A round my words share between AIs: `brief.md`.

## Step 9 — Check the writers' files

Each writer's report names only its own files. Another file written → name it in chat, and stop.

## Step 10 — Write the generation

Write `code/prototypes/<subject>/g<N>.json` with the Write tool.

```json
{"subject": "profile-header", "generation": 2,
 "who": [{"name": "Team member", "steps": ["Header"]}],
 "steps": [{"name": "Header", "ways": [{"name": "As drawn", "screens": ["Header"], "press": ""}]}],
 "unknowns": [{"id": "u1", "text": "How the state reads at a glance.", "step": "Header"}],
 "changed": ["Header"],
 "variations": [
   {"id": "v1", "direction": "Full band",
    "from": "1/v3", "route": "/profile-header/g2/v1",
    "looks": [{"n": "1", "title": "Card", "group": "A"},
              {"n": "2", "title": "Outline", "group": "A"},
              {"n": "3", "title": "Pending"}],
    "answers": {"u1": "Agreed, from the first line."}}]}
```

`direction` and each `title` hold one or two words. The round's whole direction sits in the file's one-line opening comment.

`from` is `""` for a variation with no source.

`built`, at its top, lists each real screen file it shows, from the project's root, or `[]` for one never built. `prototype.py check` refuses a round missing it, or redrawing one: each is imported whole. A record naming `flows` has no `built`.

Each variation names its AI and its session, as `"by": "Codex"` and `"session": "08"`.

From the second round, `changed` names each step it changed, the only ones checked: none named is refused. `notes` answers each thing I said of the last.

`who` and `steps` sit in every record, one look of one button included. The check refuses the record → open `record.md`, beside this file, then.

`looks` lists the numbered things the variation draws: each one's number, as its route wears it, its title, and for a look that competes, its group, one letter. None → no `looks`.

`press` is the words of a button that moves the drawing, as drawn: the check presses it. A button shown for its look alone is `""`.

Step 11's check holds this subject for me, and 1100 counts it.

## Step 11 — Check each renders

Codex drew the round → it ran this step itself, by its brief. Its turn shows me the round, by Step 12.

Otherwise, once the whole round is drawn, check it, run as the recipe's step 4 says:

```
python3 .claude/tools/prototype.py check NN <subject> g<N>
```

A script measures what I see first and each changed step, at Mac and phone size, and prints what is wrong. A checklist line failed → the round is refused, and my tab hides it. Mend each line, then check again: a refusal spends no check. My words ask the drawing to do something first → add `--do "click text=Held 2"`, in order; `type textarea=Some words`, `drag .grip 0,120` and `read .why` are the others.

Each button of each step it changed is pressed once, at Mac size, in English. My lock-in alone checks every screen, size and language. An `error: walk:` line names a button the drawing lacks, one that stays faded, or one landing elsewhere than its record says. Mend the one that is wrong, drawing or record.

It leaves four pictures a variation at most: what I see first and the changed part, on Mac and phone. Each different fault adds one, four at most. Open those it names with Read, and no other.

An `off centre`, `cut` or `its end` error is mended. A `narrow:` line is judged on its numbers, by `knowledge/0010-playbook/0015-coding/the-stack/the-screen/width.md`. A part its direction or the real page places so stays, named in chat.

A `gap:` line is what a flow's record leaves out of its charts, or names wrong. Named wrong → fix the record. Left out → Step 12 names it: I say which to draw.

Something wrong → one fix, then one last check. An agent fixing one takes `model: sonnet`, briefed with the variation's path, its route and the error. Still wrong → Step 12 says what.

Never check another way: no browser or test of your own, nothing installed.

Then run the look check: `python3 .claude/tools/prototype.py look <subject> g<N>`. It reads each new variation's own styles alone, never a locked winner. For each value it names outside my look:

- My words asked for it → keep it. Step 12 names it under "New".
- A stored value fits → put that value in its place, before I see it.
- None fits → keep it. Step 12 names it under "Outside my look".

## Step 12 — Show me

Say one line: "G<N> is built." Then one line per variation: its id, its AI in a round shared between them, its source, its direction.

The round has steps → one line per step it changed instead: its name, the button to press, what then shows. Then say once that its drawer's Screenshots tab holds those pictures, and that Full size, on my Prototypes page, shows the page alone.

A button no real page has takes one line under it: what a press does.

Several looks or sections share one variation → one line each under it: its number, then what it shows. A group's looks sit together, under its letter.

A picture inside a section takes its own line, after its section's: its number, then what it shows.

The look check's values follow, one line each: "New: the Example card's 6px gap." or "Outside my look: the Example card's 6px gap."

```
G1 is built.
v1, from none: the badge alone, in each status, three looks. 1 and 2 compete.
A · 1 — inside a card.
A · 2 — outline only.
3 — dot only, shown beside them.
```

