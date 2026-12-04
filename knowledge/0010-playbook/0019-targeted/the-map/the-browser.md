# The Browser

Up: [[the-map-MOC|The Map]]

Where my logins live. Which Chrome profile holds which site, and which session reaches it.

## Two browsers

Playwright is a session's own hidden browser. `.mcp.json` starts one for each session.

It holds no login. A page behind one shows logged out.
My Chrome holds my logins. A session reaches it through Microsoft's Playwright Extension.

## Every session reaches my Chrome

Each Chrome profile holds its own copy of the extension. It belongs to no Claude account.

`.mcp.json` gives every session one server per profile, named for its directory: `Profile 6`'s is `chrome-profile-6`.

A server connects with its profile's key, which `.claude/tools/chrome.py` reads from Chrome's own files.

A profile without the extension has no server. Chrome lets no extension click its Web Store, so I add it by hand.

## The profiles

> **Stand-in.** Each Chrome profile on this Mac: its directory, and its Chrome label.

The directory is the identity. The label is what Chrome shows.

## Sites, by profile

> **Stand-in.** Each site I sign into, its address, and the profile holding its login.

A site holds its login in its profile alone.

An address covers its subdomains: `github.com` covers `gist.github.com`.

## A command that opens a page

A command opening a page, like `cloudflared`'s login, goes through `.claude/tools/page-opener/open`, which every session finds before macOS's own `open`.

It opens each address in its row's profile. An address with no row opens nothing, and the command is told to ask me.
