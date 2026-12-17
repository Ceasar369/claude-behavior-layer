# Prototype Generation — the touch emulation

What `prototype-pick` Step 4's agent passes to `browser_run_code_unsafe` before a phone width. After it, the same with `enabled: false`.

```js
async (page) => {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
}
```
