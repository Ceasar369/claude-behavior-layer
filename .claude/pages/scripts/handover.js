/* handover.js — the handover page's own script, on the contract. */
(() => {
  "use strict";
  const picks = {};
  let D = {};
  const read = () => {
    try {
      D = JSON.parse(document.getElementById("picks").textContent);
    } catch (_e) {
      D = {};
    }
  };
  const P = () => Object.assign({ account: "", model: "", effort: "" }, picks);
  const show = () => {
    const p = Object.assign({}, D, picks);
    document.querySelectorAll(".hp .pills").forEach((g) => {
      g.querySelectorAll("button").forEach((b) => {
        b.classList.toggle("on", b.dataset.v === p[g.dataset.k]);
      });
    });
  };

  async function handOver(b) {
    const all = [b, ...document.querySelectorAll(".hp .pills button")];
    all.forEach((x) => {
      x.disabled = true;
    });
    const got = await live.post(Object.assign({ act: "handover" }, P()));
    if (got.ok) {
      b.textContent = "Saving…";
      return;
    }
    all.forEach((x) => {
      x.disabled = false;
    });
    const say = document.getElementById("say"),
      why =
        got.ok === null ? "1100 did not answer. Nothing was typed." : got.said;
    if (!say) return live.said(why);
    say.textContent = why;
    say.hidden = false;
  }

  document.addEventListener("click", (e) => {
    const go = e.target.closest("#go");
    if (go) {
      if (!go.disabled) handOver(go);
      return;
    }
    const b = e.target.closest(".hp .pills button");
    if (!b || b.disabled) return;
    picks[b.parentNode.dataset.k] = b.dataset.v;
    history.replaceState(null, "", "#" + new URLSearchParams(picks));
    show();
  });

  live.ready(() => {
    read();
    new URLSearchParams(location.hash.slice(1)).forEach((v, k) => {
      if (k in D) picks[k] = v;
    });
    show();
  });
  live.drawn(() => {
    read();
    show();
  });
})();
