# The Browser

Up: [[the-map-MOC|The Map]]

Where my logins live. Which Chrome profile holds which site, and which session reaches it.

## Two browsers

Playwright is a session's own hidden browser. `.mcp.json` starts one for each session.

It holds no login. A page behind one shows logged out.
My Chrome holds my logins. A session reaches it through Microsoft's Playwright Extension.

A page that needs no login of mine opens in the hidden browser, never in my Chrome. A public page always does: a help centre, a docs site, a marketing page.
A page that shows logged out there, and whose signed-in side the work needs, opens in my Chrome, through `session-chrome`.

Each profile keeps one window for sessions, behind mine. Their tabs sit there, grouped by session. It takes the front only when I ask to watch.

## Every session reaches my Chrome

Each Chrome profile holds its own copy of the extension. It belongs to no Claude account.

`.claude/chrome-servers.json` holds one server per profile, named for its directory. A session carries one only when launched to click, with `launch.py --chrome`. `session-chrome` launches it.

A server connects with its profile's key, which `.claude/tools/chrome.py` reads from Chrome's own files.

A profile without the extension has no server. Chrome lets no extension click its Web Store, so I add it by hand.

## The profiles

> **Stand-in.** Each Chrome profile on this Mac: its directory, and its Chrome label.

The directory is the identity. The label is what Chrome shows.

## Sites, by profile

> **Stand-in.** Each site I log into, its address, and the profile holding its login.

A site's work runs in its row's profile, even when another profile holds the same login.

A new business tool or account is made in the business profile, as its shared address.

Work naming no profile and no site runs in `Default`.

Our own sites never open in `Default` for a session. It holds iCloud Passwords, which draws a box on each password field. Chrome then cuts the session's tab, and each new try opens another. Its inboxes open there safely.

`Profile 6` refuses a session's file until I turn on Allow access to file URLs, for the Playwright Extension. Until then, the hidden browser sends it.

An address covers its subdomains.

## Inboxes, by address

> **Stand-in.** Each inbox I read, the addresses it receives, its own address, and its profile.

An address with a plus tag lands in the inbox of the address without it.

A new test address is an address we hold, with a new plus tag.

## How a row is looked up

`python3 .claude/tools/chrome.py for <a site, or an email address>` prints its row. `python3 .claude/tools/chrome.py address` makes a new test address, and prints its inbox.

## A command that opens a page

A command opening a page goes through `.claude/tools/page-opener/open`, which every session finds before macOS's own `open`.

It opens each address in its row's profile. An address with no row opens nothing, and the command is told to ask me.
