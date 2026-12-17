---
name: prototype-generation
description: Turns my words into a prototype's next generation, and builds it.
allowed-tools: Skill, Read, Glob, Grep, Write, Edit, Agent, Bash
argument-hint: "my words — a new subject, or feedback on this session's prototype · glance, compare or full sets its level; omitted, the levels protocol's default · then: — where a wave returns · omit after Send, to fold my answers"
---

# Prototype Generation

Each direction opens with what its variation shows, by "3. It shows only what my unknowns need", in `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md`. Then it says how the variation answers the unknowns.

A direction naming numbered things says which they are, looks or sections, and names each group's looks. `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md` section 4 defines all three.

## Step 1 — Know my subject

Your number, as `CLAUDE.md` defines it. Run `python3 .claude/tools/prototype.py status NN`, and act on what it prints by the table in `.claude/skills/4-prototype/SKILL.md` Step 1.

Read `knowledge/0010-playbook/0014-prototyping/prototyping-protocols/protocol-prototype-levels.md`. Its level's row says how many variations a round holds, who writes each, and what an error takes.

## Step 2 — Know which round this is

`python3 .claude/tools/clarify-page.py answers NN` says `sent` → fold it through `clarify-items`.

- A new round opens → stop.
- Every item settled → the unknowns and the variations I confirmed are the round. Go to Step 5.

A subject → Step 4. None → Step 3.

## Step 3 — Start a subject

Name the subject in one to three words, kebab-case, unused in `code/prototypes/`.

My words name one part, like a button → `python3 .claude/tools/prototype.py start NN <subject> <its file> --who "Team member" --looks "Outline, Solid"`. It writes generation 1's drawing and record, and prints the part, its look and its rules: read nothing else. Say the round in one line, as Step 5 words it. Draw each look in its file, and leave the record as it is. Then go to Step 11: Steps 6 to 10 are done.

My words or its mission name a locked subject → run `python3 .claude/tools/prototype.py copy NN <locked> <subject>`. The winner, whole, becomes its g1/v1, held by you. Go to Step 4, with my words.

My words name a screen or a flow already built → read `built.md`, beside this file: how each kind shows the real thing. Generation 1 is its first view, whatever the level. One variation, v1, from none, direction "As built", `changed` empty, written by you. Nothing is asked first: my unknowns come once I see it. Go to Step 5.

Otherwise, the levels protocol names what comes before generation 1.

It asks my unknowns first → invoke `clarify-items`, with the `then:` line I was given. Its items: my unknowns, each one question, then generation 1's variations, as many as its level's row says, each with its direction. Stop. Nothing is built before I confirm them.

It asks nothing → my words are the round. Turn them into generation 1's variations, as many as its level's row says, each with its direction. Go to Step 5.

## Step 4 — Take my feedback

Read the subject's newest `code/prototypes/<subject>/g<N>.json`.

Turn my words into the next round: each new variation, as many as its level's row says, its direction, and the variation it grows from, as `1/v3`, or none.

One round may take variations from several sources.

My words pick looks in groups, like `g1/v1 · A: look 1 · B: open` → the new variation keeps each look I picked, as a look with no group. Each open group is asked again, as new looks in the same group.

A word you cannot place → ask me one line, and stop. Never guess a direction.

## Step 5 — Say the round

Size it first, by section 12 of `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md`: an unknown resting on another's answer waits.

Say it in chat, in one line opening "G<N>'s round:", naming each variation's direction and source, each unknown it asks, and whose walk, when several walk.

A second line opens "Waits:", naming each unknown left for a later round, and the one it rests on. None waits → no second line.

A flow with a generation already → `python3 .claude/tools/prototype.py size <subject>` prints each person's counts. The walked person's line follows.

My words ask more than one prototype holds → say so on the next line, with the breakdown you suggest. A big flow's breakdown is its happy path first. Then build the round, sized: my words decide.

## Step 6 — Number the generation

Run `python3 .claude/tools/prototype.py claim <subject>`. It prints the generation's number, taken for you alone. The first is 1.

Its variations are `v1`, `v2`, …

## Step 7 — Name what it builds on

First, each word and amount already ruled for what you draw: my rulings, the flow's decisions, my co-founder's answers. A ruled word is used exactly.

An agent writing → you read none of these; each agent reads its own.

- Each source's file, `code/prototypes/src/routes/<subject>/g<N>/v<M>.tsx`.
- The real parts, styles and fixtures each variation reuses, under `code/`. Glob and Grep find them.
- A page 1100 draws: `.claude/lib/page.py`'s shell, `SHELL`, its style in `.claude/pages/styles/shell.css`, and the CSS of each page it borrows from.

Before calling a look new, check what is already ruled: the page rules atop `.claude/lib/page.py`, the protocols in `knowledge/0010-playbook/0014-prototyping/prototyping-protocols/`, and the looks I already agreed.

A look nobody has ruled stops the build. It comes to me as a `clarify-items` item, and the build waits for my answer.

## Step 8 — Write each variation

Its level's row says the session writes it → write it yourself, by `brief.md`.

Otherwise launch one `general-purpose` agent per variation, each on the model its level's row names, or the one my words name, within `.claude/rules/thinking.md`'s "Six agents at most". Add `effort` to an agent only when my words name one.

A round my words share between AIs, by `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-an-outside-ai.md`, and the brief each writer receives: `brief.md`, beside this file.

## Step 9 — Check the agents' files

Each agent's report names only its own file. Another file written → name it in chat, and stop.

## Step 10 — Write the generation

Write `code/prototypes/<subject>/g<N>.json` with the Write tool.

```json
{"subject": "profile-header", "generation": 2,
 "who": [{"name": "Team member", "steps": ["Header"]}],
 "steps": [{"name": "Header", "ways": [{"name": "As drawn", "screens": ["Header"], "press": ""}]}],
 "unknowns": [{"id": "u1", "text": "How the state reads at a glance.", "step": "Header"}],
 "variations": [
   {"id": "v1", "direction": "Full band",
    "from": "1/v3", "route": "/profile-header/g2/v1",
    "looks": [{"n": "1", "title": "Card", "group": "A"},
              {"n": "2", "title": "Outline", "group": "A"},
              {"n": "3", "title": "Pending"}],
    "answers": {"u1": "Agreed, from the first line."}}]}
```

`direction` and each `title` hold one or two words, by section 4 of `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md`. The round's whole direction sits in the file's one-line opening comment.

`from` is `""` for a variation with no source.

`built`, at its top, lists each real screen file it shows, from the project's root, or `[]` for one never built. `prototype.py check` refuses a round missing it, or redrawing one: each is imported whole. A record naming `flows` has no `built`: `record.md` says how the check finds them.

A round shared between AIs names each variation's, Claude included, as `"by": "Codex"`. Its card shows it.

`who` and `steps` sit in every record, one look of one button included. `record.md`, beside this file, writes several viewers, languages, data sets, and a flow.

`looks` lists the numbered things the variation draws: each one's number, as its route wears it, its title, and for a look that competes, its group, one letter. None → no `looks`.

`press` is the words of a button that moves the drawing, as drawn: I read it on my Steps tab, and the check presses it. A button shown for its look alone is `""`.

Writing it holds this subject for me, through `.claude/hooks/prototype-hold.py`, and 1100 counts it.

## Step 11 — Check each renders

Once the whole round is drawn, check it whole:

```
python3 .claude/tools/prototype.py check NN <subject> g<N>
```

It opens each variation in a hidden browser, at Mac and phone size, and prints what is wrong. My words ask the drawing to do something first → add `--do "click text=Held 2"`, in order; `type textarea=Some words`, `drag .grip 0,120` and `read .why` are the others.

A record naming buttons is walked too: each step it changed opens, and each of its buttons is pressed, in English and French. Each person's happy path is walked whole. An `error: walk:` line names a button the drawing lacks, one that stays faded, or one landing elsewhere than its record says. Mend the one that is wrong, drawing or record. Write no walk of your own.

It pictures each screen of each look, at both sizes, and each press. Once it reads clean, or its last check is done, plain code keeps one picture a screen, a repeat once, and a fault's first.

Open each picture it names with Read, and look: it is what I will see.

An `off centre`, `cut` or `its end` error is mended. A `narrow:` line is judged on its picture, by `knowledge/0010-playbook/0015-coding/the-stack/the-screen/width.md`. A part its direction or the real page places so stays, named in chat.

A `gap:` line is what a flow's record leaves out of its charts, or names wrong. Named wrong → fix the record. Left out → Step 12 names it: I say which to draw.

Something wrong → as its level's row says: one fix, then one last check. An agent fixing one takes `model: sonnet`, briefed with the variation's path, its route and the error. Still wrong → Step 12 says what.

Never check another way: no browser or test of your own, nothing installed.

Then run the look check: `python3 .claude/tools/prototype.py look <subject> g<N>`. It reads each new variation's own styles alone, never a locked winner. For each value it names outside my look:

- My words asked for it → keep it. Step 12 names it under "New".
- A stored value fits → put that value in its place, before I see it.
- None fits → keep it. Step 12 names it under "Outside my look".

It never blocks the generation.

## Step 12 — Show me

Say one line: "G<N> is built." Then one line per variation: its id, its AI in a round shared between them, its source, its direction.

The round has steps → one line per step it changed instead: its name, the button to press, what then shows. Then say once that my Screenshots tab holds each picture, and that Open, on my Prototype tab, shows the page in Chrome.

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

## Never

Never build before the round's line is said in chat.
