# 15 — Chrome

A session clicking in your own Chrome, with your logins.

## What it needs

Google Chrome, and Microsoft's Playwright Extension in each profile you use. It belongs to no Claude account, so a session on any account drives your Chrome.

Add it by hand, from the Chrome Web Store. Chrome lets no extension click its store, so no session can.

Then press its icon once. It makes the profile's key, which `.claude/tools/chrome.py` reads from Chrome's own files. A session never asks you for it.

## Your first try

In any session:

```
/session-chrome open https://example.com in a new tab, read its heading and its one link's address, then close the tab. Read only: click nothing, type nothing.
```

Your session starts without your Chrome. So it launches a helper session that carries it, on any account, and says: "Session 05 clicks in your Chrome." The line names no profile, so the helper takes `Default`, through the `chrome-default` server of `.claude/chrome-servers.json`.

The helper works in a tab of its own, inside its own tab group, in a window behind yours. Your tabs stay out of its reach. Done, it stops itself, and your session gives you its answer.

In my walk, the first call read the key and opened the page in four seconds. It met no prompt, in the pane or in Chrome.

It found no heading: the page held none. Its one link, "Learn more", goes to `https://iana.org/help/example-domains`.

A site behind a login waits for your hands. Sign each one in, in its profile, before a session needs it.

## Your own profiles

`knowledge/0010-playbook/0019-targeted/the-map/the-browser.md` names your profiles, and the sites each one holds. Three stand-ins wait there for yours: 20.

The layer gives you one server, for `Default`. Each other profile takes its own, named for its directory: `Profile 2` drives through `chrome-profile-2`.

1. In `.claude/chrome-servers.json`, copy `chrome-default`'s entry. Rename it, and set its `--profile-dir-name` to the directory.
2. In `.claude/settings.json`, copy `chrome-default`'s tools in the `allow` list, under the new name.

A helper launched after that reaches the profile.

## Unproven here

- `/session-chrome` by its new name, and its helper. My walk ran its older name, and its session clicked itself.
- A page behind a login. My walk read an open page.
- A profile past `Default`, on your Mac. Mine reached two more.

## Check

- Its answer names the link `https://iana.org/help/example-domains`.
- Chrome holds no example.com tab after it.
