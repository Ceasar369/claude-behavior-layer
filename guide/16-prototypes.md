# 16 — Prototypes

Your prototypes app, built once, then one generation of a prototype, and its lock-in.

## What it does

`/4-prototype` prototypes what you cannot yet picture, one generation of variations at a time. Each variation is a page you look at. 1100 draws the prototype page around it, at `/proto/`. Your project's own prototypes app, on 1400, only serves the variations.

My layer brings the family without an app. Your first prototype mission builds yours.

## Without its app

In session 02:

```
/4-prototype a welcome card
```

It answers in one line, and stops:

```
This project has no prototypes app in code/prototypes/. Its first prototype mission builds one.
```

Nothing is written. In my walk: 50 seconds.

## Build the app

Type into 02:

```
Then run this project's first prototype mission: build its prototypes app in code/prototypes/.
```

It ran `/5-coder` itself. No team lead, no mission file. In my last walk: twenty-one minutes. An agent of its own first mapped what my layer expects of the app, for eight and a half of them.

My walk's app ran on Vite, React and TanStack Router, installed by pnpm: 84 packages, over the network, once. Its `node_modules/` holds 89 MB.

My last walk's build picked that stack from my layer's own files, and took its packages from the network. It did look at which processes held my 1100 and 1400.

**Its config, as a template.** The app's `code/prototypes/vite.config.ts` sets two things my layer needs: the port, read from `PORT`, and the base, `/proto/`. Mine reads:

```
import { tanstackRouter } from "@tanstack/router-plugin/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

// The whole app sits here, prototypes.py's BASE. 1100 passes every address
// under it through to this port, so 1100 frames the app from its own
// origin: the Claude app's browser panel refuses a frame from another port.
const BASE = "/proto/";

// Every prototype is a route here. None calls a backend, so the environment
// gives only the port.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const port = Number(env.PORT);
  if (!Number.isInteger(port)) throw new Error("PORT is not set.");
  return {
    base: BASE,
    plugins: [
      tanstackRouter({ target: "react", autoCodeSplitting: true }),
      react(),
    ],
    server: { port, strictPort: true, allowedHosts: [".ts.net"] },
  };
});
```

If your session's build writes another, hold it to those two.

**`node_modules/` stays out of git.** My layer's `.gitignore` holds it, among its four lines: `__pycache__/`, `.claude/settings.local.json`, `.claude/state/`, `node_modules/`. No `/8-ship` carries the app's 89 MB.

**Its band entry.** The build also wrote a `band` into `.claude/project.json`, so `/00-sessions-dashboard` serves the app on 1400. In my walk, the file then read:

```
{"name": "Newcomer Trial", "branch": "main", "band": {"servers": {"Prototypes": {"1400": "Prototypes"}}, "command": "pnpm --dir code/prototypes dev"}}
```

Then type `/00-sessions-dashboard`. With no word after it, it starts 1100 and your band 00, the app with it. `restart` swaps 1100 alone.

## One generation

In 02, type:

```
/4-prototype a welcome card, with Claude
```

A fresh session opens below 02, and draws from your words alone. Leave out "with Claude", and a Codex session draws: it needs a Codex account, 04.

With no level named, it draws at Glance: one variation, v1. Its page is `http://localhost:1100/proto/?subject=welcome-card`. Once the round is drawn, the turn names its session, never an address: open that session's Prototype tab on 1100. Your next words go to that session, and it draws the next generation.

Then, in its pane:

- `/prototype-pick` gives its own pick, with what speaks for and against it. In my walk: 42 seconds.

## Lock it in

A lock-in is your yes to build. So lock only a look you want in your app. In a trial folder with no app, stop here.

On the page, press the Pick bar under v1. Then press Send, with no words typed. A fresh Claude session opens, and builds the look in your code. It ends the session that drew it, and removes the prototype once the look is live.

If Send is refused, the page says why. Then tell the session that drew it, in its pane: `I lock in g1/v1.`

1100's `/proto/`, with no subject named, draws the library: every winner under Picked, then every other prototype under Not picked.

`/prototype-rules` looks for rules a round teaches. In my walk it found nothing to write: "No new rules". On a fresh layer it has nowhere to write a rule for a product's screens until you make that place.

`/prototype-remove welcome-card` removes an unlocked prototype. It keeps a locked winner. A hook answers:

```
UserPromptSubmit operation blocked by hook: welcome-card keeps its winner, g1/v1, until the session building it removes it. Nothing was removed.
To remove it anyway, type /prototype-remove welcome-card winner
```

**With the shift from 03.** Your app takes 21400, beside another project's 1400. Nothing waits on the other project.

**Without the shift.** One project at a time. While my band 00 runs, 1400 is my other project's app: this project's app cannot take the port, and its prototypes never reach 1400. `/00-sessions-dashboard`, bare, is refused there, as `restart` is in 03.

My last walk's build then served its own copy, on 1481, and named that port in every move: "Until it stops, this project's prototypes show only on 1481."

To give 1400 to this project, stop my band 00 in my other project first, with `/00-sessions-dashboard stop`. Then start this project's.

## Unproven here

- The app on npm alone, with no pnpm.
- `/00-sessions-dashboard` serving the app on 1400. My walks served it on other ports, beside my own band 00.
- The app on 21400, under the shift. No walk ran it.
- Without the shift: stopping my band 00, so this project's app takes 1400. No walk stopped mine.
- A fresh session drawing from your words, on Claude or Codex, and the one building your lock-in. In my walk, 02 drew and locked the card itself.
- Removing a winner.

## Check

- The welcome card shows on its page.
- `code/prototypes/welcome-card/g1.json` exists, until a lock-in is built.
- `git status` lists no `node_modules/`.
