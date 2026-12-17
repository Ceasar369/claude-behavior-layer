# Prototype Generation — something already built

`prototype-generation` Step 3 reads this file, when my words name a screen or a flow already built: how its first view shows the real thing, by its kind.

- A screen. Its file imports the real screen, its console's shell from `code/prototypes/src/shells/`, and its data sets. The sets sit beside the screen, in its frontend's `src/fixtures/<screen>.ts`: name the sets it needs, each the screen's whole numbers. None yet → write that file first. A part closed inside a route file moves to a `-` file beside it, its route importing it back, drawing the same. A console with no shell file yet gets one, like `shells/shop-console.tsx`. An unbuilt screen's rail row goes in its shell's `newRows`. The record names each set as a state of its step.
- A flow. Its file imports `screens` from `code/almanac/flows/<group>/screens.tsx`, and draws the step its walk stands on, by `brief.md`'s point 11. A situation no screen draws is drawn from the same real part, with that situation's values, marked. A step opening a vendor's window draws its real part on `useBand00Send` from `code/prototypes/src/shells/band-00.ts`: band 00 opens the window it picks, live. Only a window that file names opens; any other keeps the almanac's screen. A flow on our hosted page starts by `python3 .claude/tools/prototype.py copy NN our-page <subject>`: today's real page, on the one made-up machine, `shells/hosted-machine.ts`. Its file adds its own screens through `HostedPage`'s props, in `shells/hosted-walk.tsx`.
- A docs page. Run `python3 .claude/tools/prototype-freeze.py copy <subject>`, and rework the page in the copy it prints. `prototype-freeze.py docs NN <subject> <page>` then freezes the real page twice: today's, and the reworked. The file imports both paths it prints as `?raw`, and draws them through `FrozenPage`, with `font`, from `code/prototypes/src/shells/frozen-page.tsx`. Another word changed → edit the copy, freeze it again, and import the new paths.
- A built email. Its words and marks are its key's, in `code/almanac/src/generated/emails.json`. `designed(subject, body, lang, marks)`, from `code/<sender>/backend/src/base/mail-look.ts`, draws it. Never import its `-mail.ts`: it loads its server's settings.
- A page 1100 draws. `prototype-freeze.py page <subject> <address>` freezes it, as `/p/clarify/NN`. Both looks draw that one file through `FrozenPage`; look 2's `change` rewrites only its part, with `shell.css`'s own classes. A mermaid chart is missing from it.

```tsx
const { data } = useSituation();
const set = DASHBOARD_SETS[data as keyof typeof DASHBOARD_SETS] ?? DASHBOARD_SETS.Empty;
return (
  <ShopConsoleShell screen="/dashboard">
    <DashboardView key={data} start={set.start} card={<CountsCard read={{ counts: { kind: "shown", value: set.counts } }} />} />
  </ShopConsoleShell>
);
```
