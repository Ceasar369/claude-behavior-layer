# Protocol — Deploying

Up: [[coding-protocols-MOC|Protocols]]

Saved code, on its way to my staging server: its save, its push, its deploy and its walk.

## The parts it touches

The project's branch, GitHub's checks on it, and my staging server.

The deploy tool, `pnpm deploy-to`, which the `deploy` skill alone runs.

The API file and the code library, when the change touches the API.

[[the-change-policy|The Change Policy]] rules what reaches a server.

## The steps, in order

1. An API change runs `pnpm spec` before its save. The code library is rebuilt in the same save as any API change, and its version number goes up when a change could break a caller's code. `pnpm spec --check` refuses a stale library, and a renamed or removed call under main's version.
2. A published spec only grows. The same check refuses a loss, a changed success code among them.
3. The save starts on my word. A save commits the branch whole, through `8-ship`. A deploy's own fix commits alone, through the project's own checked push.

   | Case | It commits | It pushes |
   |---|---|---|
   | A save | The branch whole, through `8-ship` | Through `8-ship`, as step 4 says |
   | A deploy's own fix | Its own files alone, as `deploy` commits them | Alone, through the project's own checked push |

   When I name nothing, it is a save.
4. The push starts on my word. While my server runs in staging, a finished build pushes by itself. Before every push, the ship runs the secret scan and lint. It pushes nothing while the scan fails, or while lint is red on a file its session wrote. The real tests and looks then start by themselves, as [[the-coding-axioms|The Coding Axioms]] axiom 8 rules. GitHub then runs what The Change Policy names. One script picks the lanes the change reaches, and `.github/workflows/checks.yml` runs them.
5. A watcher types GitHub's verdict into the pushing session, and names each failed step. A red in a file another session wrote is typed into that session. A failed check is weighed, then fixed, as `thinking.md` rules under "Finish what was asked".
6. The deploy starts on my word. The `deploy` skill runs it, the one way, and its steps stand as written there. While my server runs in staging, the push's green deploys by itself: GitHub's checks, and its real tests. "Deploy and take away" stays my word.
7. A deploy builds its own release, from git's exact commit, never the working tree. None is built at a save. The deploy tool holds the rest of the ruling.
8. A test failing in a gate has failed, as [[protocol-testing|Testing]] rules. The same commit never runs twice to pass it.
9. On my server, the release migrates, switches, restarts and takes its live test. A failed one switches back by itself.
10. The skill then walks one party through my server, and writes its proof. What the walk never showed is reported unproven.

## The lessons

Nothing sits here.
