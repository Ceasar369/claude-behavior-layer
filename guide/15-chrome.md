# 15 — Chrome

A session in your own Chrome, with your logins.

## What it needs

Google Chrome, and Microsoft's Playwright Extension in each profile you use. It belongs to no Claude account, so a session on any account drives your Chrome.

Add it by hand, from the Chrome Web Store. Chrome lets no extension click its store, so no session can.

Then press its icon once. It makes the profile's key, which `.claude/tools/chrome.py` reads from Chrome's own files. A session never asks you for it.

## Your first try

In any session:

```
/session-chrome open https://example.com in a new tab, read its heading and its one link's address, then close the tab. Read only: click nothing, type nothing.
```

My line named no profile, so it took the Default one, through `.mcp.json`'s `chrome-default` server.

The session drives it itself, in a tab of its own, inside its own tab group. Your tabs stay out of its reach. Ask for a helper, and one helper session drives it instead, on any account.

Its first call read the key and opened the page in four seconds. My walk met no prompt, in the pane or in Chrome.

It found no heading: the page holds none now. Its one link, "Learn more", goes to `https://iana.org/help/example-domains`.

A site behind a login waits for your hands. Sign each one in, in its profile, before a session needs it.

## Your own profiles

`knowledge/0010-playbook/0019-targeted/the-map/the-browser.md` names your profiles, and the sites each one holds. Two stand-ins wait there for yours: 20.

The layer gives you one server, for `Default`. Each other profile takes its own, named for its directory: `Profile 2` drives through `chrome-profile-2`.

1. In `.mcp.json`, copy `chrome-default`'s entry. Rename it, and set its `--profile-dir-name` to the directory.
2. In `.claude/settings.json`, add the name to `enabledMcpjsonServers`.
3. Copy `chrome-default`'s tools in its `allow` list, under the new name.

A session started after that reaches the profile.

## Unproven here

- `/session-chrome` by its new name. My walk ran its older name.
- A page behind a login. My walk read an open page.
- A profile past `Default`, on your Mac. Mine reached two more.

## Check

- Its answer names the link `https://iana.org/help/example-domains`.
- Chrome holds no example.com tab after it.
