# Prototype Generation — something already built

No drawer reads this file before drawing: the prototyping recipe's step 2 holds what it needs. It says, by its kind, how a first view shows the real thing.

- A change to a console's screen. Both looks are my real site, kept whole: no drawing is written. The record names one variation, look 1 Today and look 2 Proposed, sharing group A.
  1. The session holding the prototype runs `python3 .claude/tools/prototype.py site <subject> customer "Support=/help"`, or `operator`: each step's name, then its address. It keeps Today from my local site, with its data, in English and Spanish, and refuses one that differs. `--login` opens it as another made-up login. It prints the steps, like "Support English": the record's `screens` are those names.
  2. The writer makes the one change in its own copy of my code, `python3 .claude/tools/build-copy.py make NN`.
  3. The writer runs `python3 .claude/tools/prototype.py keep NN <subject> g<N>/v<M>`. It keeps Proposed beside Today, and is this round's whole check. It refuses a page that fails to draw, a Today that is not the site, and a Proposed that changes nothing. Mend what it names, then keep again.
- A screen seen as built, or in a state my local data lacks. Its file imports the real screen, its console's shell from `code/prototypes/src/shells/`, and its data sets. The sets sit beside the screen, in its frontend's `src/fixtures/<screen>.ts`: name the sets it needs, each the screen's whole numbers. None yet → write that file first. A part closed inside a route file moves to a `-` file beside it, its route importing it back, drawing the same. A console with no shell file yet gets one, like `shells/web-console.tsx`. An unbuilt screen's rail row goes in its shell's `newRows`. The record names each set as a state of its step.
- A flow. Its file imports `screens` from `code/almanac/flows/<group>/screens.tsx`, and draws the step its walk stands on, by `brief.md`'s point 11. A situation no screen draws is drawn from the same real part, with that situation's values, marked. A step opening a vendor's window draws its real part on `useBand00Send` from `code/prototypes/src/shells/band-00.ts`: band 00 opens the window it picks, live. Only a window that file names opens; any other keeps the almanac's screen. A flow on our public page starts by `python3 .claude/tools/prototype.py copy NN our-page <subject>`: today's real page, on the one made-up machine, `shells/hosted-machine.ts`. Its file adds its own screens through `HostedPage`'s props, in `shells/hosted-walk.tsx`.
- A docs page. Run `python3 .claude/tools/prototype-freeze.py copy <subject>`, and rework the page in the copy it prints. `prototype-freeze.py docs NN <subject> <page>` then freezes the real page twice: today's, and the reworked. The file imports both paths it prints as `?raw`, and draws them through `FrozenPage`, with `font`, from `code/prototypes/src/shells/frozen-page.tsx`. Another word changed → edit the copy, freeze it again, and import the new paths.
- A built email. Its words and marks are its key's, in `code/almanac/src/generated/emails.json`. `designed(subject, body, lang, marks)`, from `code/<sender>/backend/src/base/mail-look.ts`, draws it. Never import its `-mail.ts`: it loads its server's settings.
- A page 1100 draws. `prototype-freeze.py page <subject> <address>` freezes it, as `/p/clarify/NN`. Both looks draw that one file through `FrozenPage`; look 2's `change` rewrites only its part, with `shell.css`'s own classes. A mermaid chart is missing from it.

```tsx
const { data } = useSituation();
const set = DASHBOARD_SETS[data as keyof typeof DASHBOARD_SETS] ?? DASHBOARD_SETS.Empty;
return (
  <WebConsoleShell screen="/dashboard">
    <DashboardView key={data} start={set.start} card={<CountsCard read={{ counts: { kind: "shown", value: set.counts } }} />} />
  </WebConsoleShell>
);
```
