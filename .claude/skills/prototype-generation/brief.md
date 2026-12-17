# Prototype Generation — the brief

`prototype-generation` Step 8 reads this file: a round shared between AIs, and the brief each writer receives whole. A writer reads no vault: its brief carries each rule it keeps.

**My words share the round between AIs**. I choose any number from any of them, and leave any out. Claude's are written as above. Each other AI is one session, which draws its own variations, one after another, by `knowledge/0010-playbook/0011-teams/teams-protocols/protocol-an-outside-ai.md`. Codex's share goes out on my words "with Codex" alone, under its "With Codex":

1. Every variation gets the same words: one brief, the same direction, my words exactly. Only its file and its route differ. None is told of another AI, nor reads its file.
2. Write each AI's brief to `.claude/state/sessions/NN/briefs/<subject>-g<N>-<ai>.md`, naming each file it writes.
3. Launch each through `session-launch` Step 3, at once, my sentence quoted. Its message: read that brief, whole, and draw. A session of that AI already on this prototype takes the brief through `session-message` instead.
4. One stops, or leaves no file → its variation is left out of the round, and Step 12 says why. The others go on.
5. Its page shows an error in Step 11 → type the error to that session once. Still broken → left out, and said.

Each brief holds:

1. The one file it writes: `code/prototypes/src/routes/<subject>/g<N>/v<M>.tsx`. It writes nothing else. Nothing is written outside `code/prototypes/`, but a built screen's data sets and its parts' move, in Step 3.
2. Its route: `createFileRoute("/<subject>/g<N>/v<M>")`.
3. The unknowns, and its direction. It draws what its direction shows, and nothing more, by "3. It shows only what my unknowns need", in `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md`.
4. Its source file, when it has one: a variation of this subject. It starts from that file.
5. The parts, styles and fixtures to import, by relative path, from any frontend under `code/`. Its frontend's look file, `src/base/styles.css`, comes whole, as text: `import look from "<relative path>/src/base/styles.css?inline"`. The route draws it as `<style>{look}</style>`, so it lives only while the route is on screen. The variation's own new rules follow it, and nothing else is copied. A source file's copied rules leave. A real rule it changes is rewritten among its own.
6. Its data is typed in, or its built screen's data sets. No backend call, no login, no database, but a vendor's window through `shells/band-00.ts`.
7. It never edits a file it imports.
8. Its subject's own rules, by the table in `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md`, section 11. A frame or token rule no file states is unproven. Its direction outranks them.
9. Its opening comment is one line, its direction: a hook refuses a longer one. A comment where each sits marks a stand-in, a number, and every look it uses: borrowed, with its page, or new.
10. It draws the one thing I judge, as its user sees it. The tab around it picks the rest, so it draws no bar, no list to pick from, and no switch of its own for size, light or dark, language or data. It reads them through `useSituation()`, from `code/prototypes/src/situation.ts`: `who`, `step`, one of the record's screens, and `data`, the state pressed in Fill, "" for the first. Its `show` names one numbered thing: the variation draws that one alone, filling the screen, wearing no number. It never stacks looks: with no `show`, a variation with a group of looks draws its first look; one with sections draws the whole page, each section wearing its number.
11. A drawing whose own buttons move it, as a flow's, calls `useFlowWalk()` too, from `code/prototypes/src/flow-walk.ts`. It opens at `step`, empty, as `who`, every step before it done. `fill.situation` fills the form with what causes an end, by its `fill` or its name; it never presses the button. The page's own button goes where that leads, and calls `moved` with the screen's name in the record.
12. Its values come from my look, `code/tokens/tokens.css`: a colour, a space, a size, a radius by its token, never typed.
13. A part my words name, is imported from its console, never redrawn.
