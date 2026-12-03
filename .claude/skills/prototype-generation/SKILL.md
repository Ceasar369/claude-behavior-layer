---
name: prototype-generation
description: Turns my words into a prototype's next generation, and builds it.
allowed-tools: Skill, Read, Glob, Grep, Write, Agent, mcp__playwright__browser_navigate, mcp__playwright__browser_resize, mcp__playwright__browser_console_messages, mcp__playwright__browser_evaluate, mcp__playwright__browser_run_code_unsafe, mcp__playwright__browser_close
argument-hint: "my words — a new subject, or feedback on this session's prototype · glance, compare or full sets its level; omitted, the levels protocol's default · then: — where a wave returns · omit after Send, to fold my answers"
---

# Prototype Generation

Each direction opens with what its variation shows, by "3. It shows only what my unknowns need", in `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md`. Then it says how the variation answers the unknowns.

"The badge alone: a column per status the member sees, a numbered row per look" opens one.

A direction naming numbered things says which they are, looks or sections, and names each group's looks, as "looks 1 and 2 compete, 3 and 4 compete, 5 and 6 are only shown". `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md` section 4 defines all three.

## Step 1 — Know my subject

Your number, as `CLAUDE.md` defines it. Run `python3 .claude/tools/prototype.py status NN`, and act on what it prints by the table in `.claude/skills/4-prototype/SKILL.md` Step 1.

Read `knowledge/0010-playbook/0014-prototyping/prototyping-protocols/protocol-prototype-levels.md`. Its level's row says how many variations a round holds, who writes each, where each is checked, and what an error takes.

## Step 2 — Know which round this is

`python3 .claude/tools/clarify-page.py answers NN` says `sent` → fold it through `clarify-items`.

- A new round opens → stop.
- Every item settled → the unknowns and the variations I confirmed are the round. Go to Step 5.

A subject → Step 4. None → Step 3.

## Step 3 — Start a subject

Read everything my words name: the screen, its parts, its fixtures, my references.

Name the subject in one to three words, kebab-case. No folder in `code/prototypes/` holds that name.

The levels protocol names what comes before generation 1, at this level.

It asks my unknowns first → invoke `clarify-items`, with the `then:` line I was given. Its items: my unknowns, each one question, then generation 1's variations, as many as its level's row says, each with its direction. Stop. Nothing is built before I confirm them.

It asks nothing → my words are the round. Turn them into generation 1's variations, as many as its level's row says, each with its direction. A value they leave out takes a marked stand-in. Go to Step 5.

## Step 4 — Take my feedback

Read the subject's newest `code/prototypes/<subject>/g<N>.json`.

Turn my words into the next round: each new variation, as many as its level's row says, its direction, and the variation it grows from, as `1/v3`, or none.

One round may take variations from several sources.

My words pick looks in groups, like `g1/v1 · A: look 1 · B: open` → the new variation keeps each look I picked, as a look with no group. Each open group is asked again, as new looks in the same group.

A word you cannot place → ask me one line, and stop. Never guess a direction.

## Step 5 — Say the round

The round is the subject, its level, its unknowns, and each variation: its direction, and its source, as `1/v3`, or none.

Say it in chat, in one line opening "G<N>'s round:", naming each variation's direction and source: "G2's round: the head under the title, from 1/v3. The head beside the total, from 1/v1."

## Step 6 — Number the generation

The generation's number is one past the newest `code/prototypes/<subject>/g<N>.json`. The first is 1.

Its variations are `v1`, `v2`, and on.

## Step 7 — Name what it builds on

Whoever writes a variation reads every file it builds on. Name each one by path. An agent writing → read none whole.

- Each source's file, `code/prototypes/src/routes/<subject>/g<N>/v<M>.tsx`.
- The real parts, styles and fixtures each variation reuses, under `code/`. Glob and Grep find them.
- A page 1100 draws: `.claude/lib/page.py`'s shell, `SHELL`, its style in `.claude/pages/styles/shell.css`, and the CSS of each page it borrows from.

Each variation names every look it uses: borrowed, with its page, or new.

Before calling a look new, check what is already ruled: the page rules atop `.claude/lib/page.py`, the protocols in `knowledge/0010-playbook/0014-prototyping/prototyping-protocols/`, and the looks I already agreed. A look ruled there is followed, with no question.

A look nobody has ruled stops the build. It comes to me as a `clarify-items` item, and the build waits for my answer.

## Step 8 — Write each variation

Its level's row says the session writes it → write it yourself, by the brief below.

Otherwise launch one `general-purpose` agent per variation, each with `model: sonnet`, as many at once as `.claude/rules/thinking.md` "Six agents at most" allows. As one finishes, the next goes.

Each brief holds:

1. The one file it writes: `code/prototypes/src/routes/<subject>/g<N>/v<M>.tsx`. It writes nothing else.
2. Its route: `createFileRoute("/<subject>/g<N>/v<M>")`.
3. The unknowns, and its direction. It draws what its direction shows, and nothing more, by "3. It shows only what my unknowns need", in `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md`.
4. Its source file, when it has one: a variation of this subject. It starts from that file.
5. The parts, styles and fixtures to import, by relative path, from any frontend under `code/`. Its frontend's look file, `src/base/styles.css`, comes whole, as text: `import look from "<relative path>/src/base/styles.css?inline"`. The route draws it as `<style>{look}</style>`, so it lives only while the route is on screen. The variation's own new rules follow it, and nothing else is copied. A source file's copied rules leave. A real rule it changes is rewritten among its own.
6. Its data is typed in. No backend call, no login, no database.
7. It never edits a file it imports.
8. Its subject's own rules, by the table in `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md`, section 11. A frame or token rule no file states is unproven. Its direction outranks them.
9. Its opening comment names its direction, numbers and stand-ins, and every look it uses: borrowed, with its page, or new. Each stand-in is also marked where it sits.

## Step 9 — Check the files

Each variation's file exists.

Each agent's report names only its own file. Another file written → name it in chat, and stop. The session wrote it → nothing to check.

## Step 10 — Write the generation

Write `code/prototypes/<subject>/g<N>.json` with the Write tool.

```json
{"subject": "profile-header", "generation": 2,
 "unknowns": [{"id": "u1", "text": "How the state reads at a glance."}],
 "variations": [
   {"id": "v1", "direction": "A full-width band: both reviewers agreed.",
    "from": "1/v3", "route": "/profile-header/g2/v1",
    "looks": [{"n": "1", "title": "Inside a card", "group": "A"},
              {"n": "2", "title": "Outline only", "group": "A"},
              {"n": "3", "title": "The pending state"}],
    "answers": {"u1": "Agreed, from the first line."}}]}
```

`from` is `""` for a variation with no source.

`looks` lists the numbered things the variation draws, one entry each: its number, as its route wears it, its title in a few words, and for a look that competes, its group, one letter. `knowledge/0010-playbook/0014-prototyping/the-prototyping-axioms.md` section 4 defines looks, groups and sections. A variation with no numbered things has no `looks`.

Writing it holds this subject for me, through `.claude/hooks/prototype-hold.py`, and 1100 counts it.

## Step 11 — Check each renders

Open each variation's route on the port `python3 .claude/tools/prototype.py status NN` prints, with Playwright. Read its console errors, at each width its level's row names: resize first, then read them again.

A phone width emulates touch, so its touch rules apply. Before it, pass this to `browser_run_code_unsafe`. After it, the same with `enabled: false`.

```js
async (page) => {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
}
```

A favicon's 404 is no error.

Read `knowledge/0010-playbook/0015-coding/the-stack/the-screen/width.md`, and measure each screen it shows at a width from its `wide`. Resize, then pass this to `browser_evaluate`. It lists every part narrower than the column.

```js
() => {
  const column = document.querySelector(".page-column");
  if (!column) return "No column: nothing to measure.";
  const box = column.getBoundingClientRect();
  const pad = getComputedStyle(column);
  const left = box.left + parseFloat(pad.paddingLeft);
  const right = box.right - parseFloat(pad.paddingRight);
  const narrow = [];
  for (const part of column.querySelectorAll("*")) {
    const cap = getComputedStyle(part).maxWidth;
    if (cap === "none" || cap === "100%") continue;
    const rect = part.getBoundingClientRect();
    if (rect.width < 200) continue;
    if (rect.width >= part.parentElement.getBoundingClientRect().width - 4) continue;
    narrow.push(`${part.getAttribute("class")}: ${Math.round(rect.width)} wide, white ${Math.round(rect.left - left)} left, ${Math.round(right - rect.right)} right`);
  }
  return narrow.length ? narrow : "Nothing stops short of the column.";
}
```

Each part listed holds only fields or prose, or it centres: its white left equals its white right. Anything else is an error. A narrow part its direction asks for stays, named in chat.

An error → as its level's row says. An agent fixing one takes `model: sonnet`, briefed with the variation's path, its route and the error. A fix is checked again.

Never take a screenshot.

Close the Playwright page when every variation renders.

## Step 12 — Show me

1100 frames the generation from the prototypes app, under my number on its rail.

Say one line: "G2 is built." Then one line per variation: its id, its source, its direction.

A button a variation invents, one no real page has, takes one line under it: what a press does.

Several looks or sections share one variation → one line each under it: its number, then what it shows. A group's looks sit together, under its letter.

A picture inside a section takes its own line, after its section's: its number, like 3.1, then what it shows.

```
G1 is built.
v1, from none: the badge alone, in each status, three looks. 1 and 2 compete.
A · 1 — inside a card.
A · 2 — outline only.
3 — dot only, shown beside them.
```

## Never

Never write outside `code/prototypes/`.

Never delete a variation. Only a lock-in or a removal does.

Never build before the round's line is said in chat.

Never add your pick.
