# Protocol — A Fast Page

Up: [[pages-protocols-MOC|Pages Protocols]]

When the subject is a page 1100 draws, new or changed, or the server and scripts it shares: how it stays fast and light, under load.
Run by: `coder-behaviour`, `thinker-behaviour`.

## The parts it touches

Behaviour. The page, 1100's server, and the browser holding them both.

A browser asks one address for six things at once, over every tab. A seventh waits, whoever asked.

[[the-behaviour-axioms|The Behaviour Axioms]] hold the floor.

## The questions, in order

1. Does what I look at load first? The rest asks for its files only once the big picture shows.
2. Is each small picture a still? A live page shown small still costs a whole page. A still is drawn once, then again when its files change.
3. Does waiting for news leave the page's files their place? A watch is asked at `watchAt`, in `.claude/pages/scripts/shell.js`, never at the page's own address. One watch carries any number of pages.
4. Does a page inside a drawing ask for nothing? It stands as drawn.
5. Does a hidden page do no work? It lets go of its watch, and asks once when it shows again.
6. Is it timed under load? `fix.py check` runs `.claude/tools/page-speed.py` on every page change. It asks each page of its server, and opens a browser only where a script changed. It refuses a failed or slow page. A heavier one is mine to rule: show me what grew, and what it buys. A style that slows drawing is never seen: time that one yourself.

## The lessons

- A hidden browser opening one page alone sees nothing wrong.
