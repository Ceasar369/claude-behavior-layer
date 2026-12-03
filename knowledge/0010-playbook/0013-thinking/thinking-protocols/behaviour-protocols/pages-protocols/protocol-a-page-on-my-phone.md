# Protocol — A Page On My Phone

Up: [[pages-protocols-MOC|Pages Protocols]]

When the subject is a page 1100 draws, new or changed: a tool on the main left rail, or a session's tab.

## The parts it touches

Behaviour. The page, on my Mac and on my phone. I drive my sessions from my iPhone 13, through Tailscale, as much as from my Mac.

Every page rule naming a phone holds, atop `.claude/lib/page.py`.

[[the-behaviour-axioms|The Behaviour Axioms]] hold the floor.

## The questions, in order

1. Is it designed for both screens? My Mac, and my phone held upright. A prototype of the page shows both. On the phone, the page sits inside 1100's frame, beside its left rail. Design for that width, not the phone's whole glass.
2. Does the phone's look sit under a touch-screen rule? No hover, a coarse pointer. My Mac never reads it, however narrow its pane. The Mac's look stays as it was, unless I ask.
3. Does each line give its width to what matters? The main thing on each line takes most of its width: a name, a title, a message. A column sized by its widest cell takes that width from every row. On the phone, each row sizes its own. A rail, a column or a gap with nothing in it gives its width back. A word never stands one letter per line.
4. Does it stay light? A page redrawn at every move stays light. My phone fetches it whole, over Tailscale.
5. Does it hold in a hidden browser posing as my phone? Drive it yourself: an iPhone 13 upright, 390 by 844, touch on. Open it through 1100's home, at its own tab, on real data. Then held sideways. Show it empty, and crowded: a long name, a long time, a warning. A stand-in row says it is one. Check that nothing runs past the right edge, that no word breaks letter by letter, and that every tap is 44 by 44.
6. Does it hold on the iOS Simulator? Open the page there, in Safari, through `.claude/tools/phone.py`: open, turn, picture, read the screen. Upright and sideways, save each picture, and judge it. Its taps on a page, typing and scrolling are unproven.
7. Is the Mac's look unchanged? Check it on a Mac-sized window.
8. Where do its screenshots go? Save each for my Screenshots tab, as `.claude/rules/talking.md` rules. Done names its journey.

## The lessons

- A page that works on my Mac alone is half built.
- A hidden browser is not my iPhone.
