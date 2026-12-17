# Protocol — Deploying

Up: [[coding-protocols-MOC|Protocols]]

Saved code, on its way to my staging server: its save, its push, its deploy and its walk.
Run by: `ship-deploy`.

## The parts it touches

The project's branch, GitHub's checks on it, and my staging server.

The deploy tool, `pnpm deploy-to`, which the `ship-deploy` skill alone runs.

The API file and the code library, when the change touches the API.

[[the-change-policy|The Change Policy]] rules what reaches a server.

## The steps, in order

1. An API change runs `pnpm spec` before its save. The code library is rebuilt in the same save as any API change, and its version number goes up when a change could break a caller's code. `pnpm spec --check` refuses a stale library, and a renamed or removed call under main's version.
2. A published spec only grows. The same check refuses a loss, a changed success code among them.
3. The push starts on my word, as `.claude/rules/talking.md` rules under "Your move", through `8-ship`, as its skill names each typing. The commit goes to GitHub at once, and GitHub runs the tests. This Mac's own checks, its real vendor tests and looks, run beside GitHub's. A red, here or on GitHub, reaches the pane of the session that wrote its file. That session fixes it at its cause, never by loosening a test, names each fix in its turn, and pushes again on the same word, three reds at most.
4. GitHub then runs the secret scan and the lanes the change reaches, as the project's own script picks them. A sliced lane runs only the test files a change reaches, as the project's own script plans them. Every lane runs whole each night. A watcher types GitHub's verdict into the pushing session, and a red in another session's file into that session. A failed check is weighed, then fixed, as `thinking.md` rules under "Finish what was asked".
5. A green push deploys by itself, through the `ship-deploy` skill. "Deploy and take away" stays my word.
6. A test failing in a gate has failed, as [[protocol-testing|Testing]] rules. The same commit never runs twice to pass it. Only I restart GitHub's checks.

## The lessons

Nothing sits here.
