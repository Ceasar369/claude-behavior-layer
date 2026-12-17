# Protocol — Backend

Up: [[coding-protocols-MOC|Protocols]]

Backend code, in any layer: a route, a subject, a migration, or their tests.
Run by: `coder-backend`.

## The parts it touches

One layer's `backend/`, as [[the-layout|The Layout]] places its folders.

Its spec too, when it has one, which only `pnpm spec` writes.

## The steps, in order

1. Place each change where The Layout puts it.
2. A schema change is a new migration, as [[the-tools|The Tools]] rules. Band 00 reads the same database, as [[running-locally|Running Locally]] rules. So the change stays additive. A later migration drops the old shape, once every server has moved off it.
3. A new block gets a test only for a reason [[protocol-testing|Testing]] lists, beside it.
4. An email's words obey [[words|Words]], as a screen's do. A fresh agent reads them, and I rule them, as [[protocol-screen|Screen]] rules a screen's new sentences.
5. Run its tests, then pass its gate, as [[protocol-testing|Testing]] rules.
6. Prove each door with `curl` and a cookie jar, on the port [[the-coding-axioms|The Coding Axioms]] gives you in axiom 2.

## The lessons

Nothing sits here.
