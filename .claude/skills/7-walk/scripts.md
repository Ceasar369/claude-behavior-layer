# The walk's browser scripts

Each script a walk runs in its own Playwright, copied whole. `<the address>` is the one address a script names.

## A picture of the whole page

The apps scroll inside a panel, so a full-page screenshot alone stops at the window. Four calls, in order.

1. `browser_evaluate`, this function. It answers the page's whole height.

```js
() => innerHeight + Math.max(0, ...[...document.querySelectorAll("*")].filter((e) => /auto|scroll/.test(getComputedStyle(e).overflowY)).map((e) => e.scrollHeight - e.clientHeight))
```

2. `browser_resize` to the width you walk at, and that height.
3. `browser_take_screenshot`, with its `filename`, and `fullPage` true.
4. `browser_resize` back to the width and height you walk at.

## A page's text

`browser_evaluate`, this function.

```js
() => `Address · ${location.href}\nTitle · ${document.title}\n\n${document.body.innerText}`
```

## A docs page's text

`browser_evaluate`, this function. It keeps the article alone: every tab of every code sample, and each link with its address.

```js
async () => {
  if (location.pathname.startsWith("/api")) return `Address · ${location.href}\n\n${document.querySelector("main").innerText}`;
  const art = document.querySelector("main .prose");
  const wait = () => new Promise((r) => setTimeout(r, 150));
  const press = (tab) => tab?.dispatchEvent(new MouseEvent("mousedown", { bubbles: true, button: 0 }));
  const samples = [];
  for (const box of art.querySelectorAll(".code-block-wrapper")) {
    const tabs = [...box.querySelectorAll('[role="tab"]')];
    const parts = [];
    for (const tab of tabs.length ? tabs : [null]) {
      press(tab);
      await wait();
      const shown = tab ? document.getElementById(tab.getAttribute("aria-controls")) : box;
      parts.push("```" + (tab?.innerText.trim() ?? "") + "\n" + (shown.querySelector("code") ?? shown).textContent.trimEnd() + "\n```");
    }
    press(tabs[0]);
    samples.push(parts.join("\n"));
  }
  await wait();
  const copy = art.cloneNode(true);
  copy.querySelectorAll(".code-block-wrapper").forEach((box, i) => {
    const pre = document.createElement("pre");
    pre.textContent = samples[i];
    box.replaceWith(pre);
  });
  const header = copy.querySelector("header");
  header?.replaceWith(header.querySelector("h1") ?? "");
  copy.querySelectorAll("time").forEach((t) => t.parentElement.remove());
  copy.querySelectorAll("[data-pagefind-ignore], button, svg").forEach((e) => e.remove());
  copy.querySelectorAll("h1, h2, h3, h4, h5, h6").forEach((h) => {
    h.querySelectorAll('a[href^="#"]').forEach((a) => a.remove());
    h.prepend("#".repeat(h.tagName[1]) + " ");
  });
  copy.querySelectorAll("a[href]").forEach((a) => a.replaceWith(`[${a.textContent.trim()}](${a.href})`));
  copy.querySelectorAll("li").forEach((li) => li.prepend(li.parentElement.tagName === "OL" ? `${[...li.parentElement.children].indexOf(li) + 1}. ` : "- "));
  copy.querySelectorAll("details").forEach((d) => { d.open = true; });
  copy.style.cssText = `position: absolute; left: -99999px; top: 0; width: ${art.offsetWidth}px`;
  document.body.append(copy);
  const text = copy.innerText.replace(/\n{3,}/g, "\n\n").trim();
  copy.remove();
  return `Address · ${location.href}\n\n${text}`;
}
```

## A virtual passkey or security key

Before its first move, `browser_run_code_unsafe`, this function.

```js
async (page) => {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("WebAuthn.enable");
  return cdp.send("WebAuthn.addVirtualAuthenticator", { options: { protocol: "ctap2", transport: "internal",
    hasResidentKey: true, hasUserVerification: true, isUserVerified: true } });
}
```

## Offline, then back online

Offline: `browser_evaluate`, this function.

```js
() => { window.__realFetch = window.fetch; window.fetch = () => Promise.reject(new TypeError('Failed to fetch')); }
```

Back online: `browser_evaluate`, this function.

```js
() => { window.fetch = window.__realFetch; }
```

## A tab left, then found again

Once back on the tab, `browser_evaluate`, this function.

```js
async () => {
  const seen = (state) => {
    Object.defineProperty(document, "visibilityState", { value: state, configurable: true });
    Object.defineProperty(document, "hidden", { value: state === "hidden", configurable: true });
    document.dispatchEvent(new Event("visibilitychange"));
  };
  seen("hidden");
  await new Promise((r) => setTimeout(r, 500));
  seen("visible");
  delete document.visibilityState;
  delete document.hidden;
  await new Promise((r) => setTimeout(r, 2000));
}
```

## An upload held twenty seconds

`browser_run_code_unsafe`, this function. It holds POST alone, in every tab of the browser.

```js
async (page) => {
  await page.context().route("<the address>", async (route) => {
    if (route.request().method() === "POST") await page.waitForTimeout(20000);
    await route.continue();
  });
}
```

## A send whose answer is lost

`browser_run_code_unsafe`, this function. The send lands, and its answer never arrives. A cookie that answer sets still lands in the browser.

```js
async (page) => {
  await page.context().route("<the address>", async (route) => {
    if (route.request().method() === "POST") {
      await route.fetch();
      await route.abort();
    } else {
      await route.continue();
    }
  });
}
```

## Ending a hold or a lost answer

`browser_run_code_unsafe`, this function.

```js
async (page) => { await page.context().unroute("<the address>"); }
```
