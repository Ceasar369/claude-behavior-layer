---
name: drive-chrome
description: Drives my Chrome, in each profile the work needs, from any session on any account, itself or through one helper session. "Drive my Chrome …" means this skill.
allowed-tools: Read, Glob, Grep, Skill
argument-hint: "[a profile or a site, then the work] — neither drives Default"
---

# Drive Chrome

Each Chrome profile holds Microsoft's Playwright Extension. Every session reaches it through one server per profile, whatever its Claude account.

A server is named for its profile's directory: `Profile 6` drives through `chrome-profile-6`, `Default` through `chrome-default`.

`.mcp.json` names them. A profile with no server there has no extension yet.

Your number is NN, as `CLAUDE.md` defines it.

## Step 1 — Know who drives

My words ask for a helper session → Step 2.

Your message names a session to report to → you are that helper. Step 3.

Otherwise → you drive it yourself. Step 3.

## Step 2 — Launch the helper

```
python3 .claude/tools/launch.py session --model <model> --effort <effort> --name "<one to three words>" --message "/drive-chrome <my words, whole>. The route: <each page's address and each choice, in order>. Report to session NN."
```

Before it, research the route, as Step 4 says.

Its model and effort are the row "Clicking in my Chrome" of `knowledge/0010-playbook/0011-teams/the-models.md`. Its account is the order's next, like any launch.

It prints the pane, then the helper's number, MM. Say one line: "Session MM drives your Chrome."

Invoke `session-control` with MM. Tell it each next step. Check every file its report names.

It reports a wait for my hands → end your turn on its Action, whole. My word goes on to MM.

The work I asked is done → stop it.

## Step 3 — Pick the profiles

A profile named → that one.

Each site the work touches → its row in `knowledge/0010-playbook/0019-targeted/the-map/the-browser.md`. An inbox is a site.

Nothing named → `Default`.

A profile with no server above → its reason, in one line, is your whole report. Go to Step 8.

## Step 4 — Research the route

Before any click, research the route on each site the work touches: every page, in order, and every choice on it. Read the site's own help pages, the references first, as `.claude/rules/thinking.md` says under "Read before reasoning".

A route that forks, like a standard or an advanced sign-up, is settled here. A helper never picks one: its message carries the route.

## Step 5 — Drive in your own tabs

Load every tool the work needs, in one ToolSearch call: `+chrome-profile-6 browser`, for `Profile 6`.

The first call reads the profile's key, in a few seconds. The extension then opens a tab of yours, in its own tab group.

My own tabs stay out of your reach.

Follow the route, page by page. A helper meeting a page the route never named reports it, and waits.

A page asks me to log in → wait for my hands.

A page waits on an emailed code or link → open that inbox in its profile's server. Type the code, or open the link. Then back to the route.

## Step 6 — Save what you capture

Take each screenshot with `browser_take_screenshot`. It returns a path.

Copy each file into the folder my words name. Its name says what it shows.

Copy it too to `.claude/state/sessions/NN/walk/chrome/<the site>/<the task, in two words>/<number>-<what it shows>.png`, NN your own number, numbered in order: my Screenshots tab shows it.

No folder named → the references. `knowledge/0010-playbook/0019-targeted/the-map/outside-the-project.md` names its folder, and how a capture joins it.

## Step 7 — Close your tabs

Call `browser_close` on each server you used.

## Step 8 — Report

A helper types its report to the session it reports to, MM:

```
python3 .claude/tools/panes.py say --to MM --line "Session NN reports: <what you did, and every file saved, by path>"
```

Then it waits for that session's next step, or its stop.

Driving it yourself → report to me in your turn.

## Wait for my hands

Only my hands clear a login page, or a connection the extension asks me to allow.

A login page → first reach every other site the work needs. Each login page keeps its own tab.

Then one Action names every fix, and nothing else. A helper sends it to its session:

```
python3 .claude/tools/panes.py say --to MM --line "Session NN reports: waiting for your hands. Action: <every fix>"
```

- Login pages → "Action: log into GitHub and Google in my tabs. Then type logged in."
- A connection to allow → "Action: press Allow in the Work window. Then type allowed."

Close no tab.

My word resumes the step that waited. Still blocked → wait again.

## Never

Never do what `.claude/rules/talking.md` lists as my hands' alone, under "Your move". A login page is one. Each waits for my hands.

A real person's inbox waits for my hands.

Never drive a profile Step 3 did not pick.

Never touch a tab you did not open.

A helper never talks to me. Its words go to the session it reports to.
