# Protocol — The Prototyping Recipe

Up: [[prototyping-protocols-MOC|Protocols]]

When anything I can see is prototyped: a button, a chart, a page, an email, a whole journey.
Run by: `4-prototype`, `prototype-generation`, `prototype-lock-in`, `prototype-pick`, `prototype-rules`.

`NN` is your number. Every command below opens with `python3 .claude/tools/`. You draw alone, and you launch nobody to help.

Before drawing, you read three things: your brief, this recipe, and the page you change. Nothing else, unless your check fails on it: no vault index, no rule, no skill, no check code, no web.

- Your brief is the message that opened your round, or the file it names.
- The page you change is its file, with the parts it draws. From the second round, it is the newest round: its drawing, its `g<N>.json` in `code/prototypes/<subject>/`, and what I sent, in `notes.json` beside it.

A round aims at two minutes, from my words to its page.

## 1 · Name what I ask

My words are the round, exactly. A word or an amount your brief says I ruled is used exactly. A clash with my words comes to me.

Say the round in one line, before drawing: "G1's round:", its row of step 2's table, its base, what changes, what it asks.

- A page named, and no change → it shows as built, alone. My questions come once I see it.
- A value I left out, a translated word included → a stand-in, marked in a comment.
- A word you cannot place → ask me one line, and stop.
- A doubt in my words → answer it first, and draw nothing.
- Research I ask for → it runs first, and I see it before any drawing.
- One answer changes another question → that question goes first, alone. A second line, "Waits:", names the rest.
- A journey → one person a round, the happy path first. `prototype.py size <subject>` counts each person's. My words ask more than one prototype holds → say so, with a breakdown, then draw what I asked.

How many variations: one, unless I say. "Compare" is two or three. "Full" is one for each open question, each asked first through `clarify-items`. Several looks share one variation. Several fixes take one variation each, holding two looks, Today then Proposed, each the page whole, alone.

## 2 · Pick the base, and copy it

Take the first row that fits. My words naming a locked look always win: it is copied whole, as a journey's is. Two rows still fit → the one keeping more of what is real.

| What I ask | Its base | How you take it |
|---|---|---|
| A journey, seen as a map | `walk-steps` g11/v1, my locked look | `prototype.py copy NN walk-steps <subject>` |
| A change to a page that exists | That page, kept live as Today | Its kind, below |
| A button, a chart, a component | The real part, then its page | `prototype.py start NN <subject> <its file> --who "<who looks>" --looks "<each look>"`. It prints the part and its rules: read nothing more. Where it sits is asked → its page's row |
| A new page | Its console's frame, with the nearest real page's parts | `prototype.py start NN <subject> customer --who "<who looks>" --looks "<each look>"`, or `operator`. It prints the frame and the rules. Import the parts |

Your first message says it was done → a name, a number, a hold and Today are there: do none again. Otherwise the subject takes one to three words, in kebab-case, unused. `copy` and `start` claim g1. Any other way → `prototype.py claim <subject>` prints the round's number, unless my message says it is claimed.

**A page that exists, by its kind**

- **Several pages, of any kind: docs, 1100's, a console's, emails.** Each page is a step, never a look: my page gives each a row I press. Frozen ones go to `FrozenPage` by step, `looks={{ "1": { "Support": support, "Themes": themes } }}`. A console's shell takes `pages={{ "/support": "Support" }}`. A link to one then opens it.
- **A console's page.** Both looks are my real site, and no drawing is written. Its record names both, 1 Today and 2 Proposed, in group A, with the usual `route`. Each page is a step, its languages its ways: `"ways": [{"name": "English", "screens": ["Support English"], "press": ""}, {"name": "Spanish", "screens": ["Support Spanish"], "press": ""}]`.
  1. `prototype.py site <subject> customer "Support=/help"`, or `operator`, keeps Today. It prints the record's `screens`.
  2. `build-copy.py make NN` makes your copy of my code. Make the one change there.
  3. `prototype.py keep NN <subject> g<N>/v<M>` keeps Proposed. It is step 4 whole, and takes no picture. Your copy stays until I lock: the look is built from it.
- **A console's page in a state my local data lacks.** Import the real screen, its shell, and its data sets from its frontend's `src/fixtures/<screen>.ts`: Empty, Few, Full. None there → write that file first.
- **A page of 1100's.** `prototype-freeze.py page <subject> <address>` freezes it. Both looks draw that file through `FrozenPage`, from `shells/frozen-page.tsx`. Look 2's `change` rewrites its part alone, with `shell.css`'s own classes. A mermaid chart is missing from it.
- **A docs page.** `prototype-freeze.py copy <subject>` prints a copy to rework. `prototype-freeze.py docs NN <subject> <page>` freezes both. Import its two paths as `?raw`, through `FrozenPage`, with `font`.
- **An email.** Its words are its key's, in `code/almanac/src/generated/emails.json`. `designed(subject, body, lang, marks)`, from its sender's `src/base/mail-look.ts`, draws it. Never import its `-mail.ts`.
- **A flow's own screens, walked as its user.** Import `screens` from `code/almanac/flows/<group>/screens.tsx`. A situation none draws takes the same real part, with its values, marked. Our public page → `prototype.py copy NN our-page <subject>`, its own screens added in `shells/hosted-walk.tsx`. A vendor's window opens through `shells/band-00.ts`, and a paid one is priced to me first.

## 3 · Import real parts, change only what I asked

**Where.** A file is written with Write or Edit alone, never the shell. One file a variation: `code/prototypes/src/routes/<subject>/g<N>/v<M>.tsx`, its route `createFileRoute("/<subject>/g<N>/v<M>")`. A later round starts from the file I named. An older round is never edited. You write nothing outside `code/prototypes/`, but a screen's data sets, or your copy of my code. A part closed inside a route file moves to a `-` file beside it, its route importing it back.

**What.**

- A real screen, part or style is imported by relative path, whole. Never retyped, never edited.
- Its look: `import look from "<path>/src/base/styles.css?inline"`, drawn as `<style>{look}</style>`. Your own rules follow it.
- Each colour, space, size and radius is a token of `code/tokens/tokens.css`. A page of 1100's takes `.claude/pages/styles/` alone.
- Each control wears a class my look styles. A menu is a `details`, or a button with `aria-expanded`.
- No part of mine holds what you need, and my words ask for none → ask me. Never invent a look.
- Its words fit at every size of my Size menu.
- A screen showing other screens shows each one's main figure alone.
- Data is typed in. No login, no database, no call to a server.
- The file opens on one comment line: the round's direction. A stand-in, and a look you borrow, is marked where it sits.

**Only the thing I judge.** It shows as its user sees it. My page holds the sizes, light and dark, and the languages. Draw a switch for none. One drawing shows one case of one thing. Needing several → it is a journey: step 2's first row. Read them through `useSituation()`, from `code/prototypes/src/situation.ts`. `show` names one look, drawn alone. A drawing whose buttons move it calls `useFlowWalk()` too, from `flow-walk.ts`, and its `moved` names each screen it lands on.

**Its subject's rules**:

| Subject | Its rules |
|---|---|
| A product screen, the default | [[the-look\|The Look]], then the one file for your part in [[the-screen-MOC\|The Screen]] |
| One side's | The same, then its side's document, in its side's own area of the vault |
| A page of 1100's | The page rules, atop `.claude/lib/page.py` |

**Its record**, `code/prototypes/<subject>/g<N>.json`, is written last, once every file is drawn. `start` and `copy` write g1's: leave it as it stands. One look of one thing:

```json
{"subject": "save-button", "generation": 1, "built": [],
 "who": [{"name": "Team member", "steps": ["Save button"]}],
 "steps": [{"name": "Save button", "ways": [{"name": "As drawn", "screens": ["Save button"], "press": ""}]}],
 "unknowns": [{"id": "u1", "text": "Which weight reads first.", "step": "Save button"}],
 "variations": [{"id": "v1", "direction": "Two weights", "from": "", "route": "/save-button/g1/v1",
   "by": "Codex", "session": "08",
   "looks": [{"n": "1", "title": "Solid", "group": "A"}, {"n": "2", "title": "Outline", "group": "A"}]}]}
```

- `direction` and `title` hold one or two words. `from` names the source, as `1/v3`.
- `built` lists each real screen file shown, from the project's root.
- Looks sharing a `group` compete: I pick one. A part of one design is a section: a look with no group.
- Looks I picked carry on, in no group. From the second round, `changed` names each step you changed. `notes` cuts what I sent into pieces, each copied exactly, with its answer.
- Several people are several in `who`. A flow's record grows from the one you copied. The check refuses the record → open `.claude/skills/prototype-generation/record.md` then.

## 4 · One check, one mend, one last check

`prototype.py check NN <subject> g<N>`, in the foreground, once the round is whole. It measures every changed step on Mac and phone, presses each button, and opens each menu. It waits in no line: its answer comes as it ends, most within a minute. Longer, your tool moves it to the background, and its end wakes you. Meanwhile, start no second one, and edit nothing.

- A refused line → mend it, then check again. A refusal costs no check. My own words asked for that colour or part → the record's `asked` quotes them.
- An `error:` → mend it once, then check one last time. The real page places it so → leave it. Still wrong → step 5 says it.
- `narrow:` → judge it by `knowledge/0010-playbook/0015-coding/the-stack/the-screen/width.md`.
- `gap:` → a name is wrong, mend it. A case is not drawn, tell me.
- A part I must reach first → `--do "click text=Held 2"`.

Then `prototype.py look <subject> g<N>` names each value outside my look. A stored one fits → use it. Otherwise step 5 names it.

Nothing else checks a drawing: no browser of yours, no test, nothing installed. No check, no show: my page hides the round until it reads clean.

## 5 · Four pictures at most, then show me

The check takes them: what I see first and what changed, on Mac and phone. Each different fault adds one. Take none yourself: a fifth refuses the round.

Say "G1 is built.", then "Check the prototype in session NN.", never a web address. There, NN is the one session `prototype.py status` names for it, yours or not. Then one line a variation: its id, its source, what it shows. Looks go under it, by number, each group under its letter. Then each button to press, and what follows. Then each value outside my look, and each thing still wrong.

My next words come straight to you: go back to step 1.

## 6 · I lock: you close, its look kept

A look is mine to lock: I press Send on it, with no words. Never lock, pick or build one yourself.

- I asked for it myself → one fresh Claude session builds it, and ends yours. I typed the lock here → Claude runs `prototype.py builder <subject> "g1/v1 · A: look 2"`. Another AI asks me to press Send.
- A mission asked for it → its own Claude session locks and builds it, by `prototype-lock-in`, then ends yours.

Every other variation goes. The look stays until its real version is live.
