/* held-pictures.js — pictures under a feedback box, on Clarify and Prototype. */
window.heldPictures = (() => {
  const NAMED = /\[([\w.-]+\.(?:png|jpe?g|gif|webp))\]/gi;
  const rowOf = (t) => t.parentNode.querySelector(":scope > .att");
  let nn = "",
    target = () => null,
    shut = () => false,
    asked = null;

  function paint(t) {
    const row = rowOf(t);
    if (!row) return;
    const names = [...new Set([...t.value.matchAll(NAMED)].map((m) => m[1]))];
    if (row.dataset.held === names.join()) return;
    row.dataset.held = names.join();
    for (const x of row.querySelectorAll(".chipf")) x.remove();
    for (const name of names) {
      const chip = document.createElement("span"),
        pic = document.createElement("img"),
        word = document.createElement("span"),
        cross = document.createElement("button");
      chip.className = "chipf";
      pic.src = `/raw/${nn}/sent/${encodeURIComponent(name)}`;
      pic.alt = "";
      word.className = "nm";
      word.textContent = name;
      cross.type = "button";
      cross.className = "b0 x";
      cross.textContent = "✕";
      cross.dataset.name = name;
      cross.setAttribute("aria-label", `Remove ${name}`);
      chip.append(pic, word, cross);
      row.append(chip);
    }
  }
  function say(t, value) {
    t.value = value;
    t.dispatchEvent(new Event("input", { bubbles: true }));
  }
  const read = (file) =>
    new Promise((done, failed) => {
      const r = new FileReader();
      r.onload = () => done(String(r.result).split(",")[1] || "");
      r.onerror = failed;
      r.readAsDataURL(file);
    });
  async function add(t, files) {
    for (const file of files) {
      const got = await live.post(
        {
          act: "picture",
          session: nn,
          name: file.name || "image.png",
          data: await read(file),
        },
        location.pathname,
      );
      if (!got.ok) live.said(got.said);
      else say(t, `${t.value}${/\S$/.test(t.value) ? " " : ""}[${got.said}]`);
    }
  }

  // Never in the page: 1100's next picture of it would take it away.
  const pick = document.createElement("input");
  Object.assign(pick, {
    type: "file",
    multiple: true,
    accept: "image/png,image/jpeg,image/gif,image/webp",
  });
  pick.addEventListener("change", () => {
    if (asked) add(asked, [...pick.files]);
    pick.value = "";
  });
  document.addEventListener("click", (e) => {
    const b = e.target.closest(".att .clip, .att .x");
    if (!b) return;
    const t = b.closest(".att").parentNode.querySelector("textarea");
    if (shut()) return;
    if (b.matches(".clip")) {
      asked = t;
      pick.click();
    } else
      say(
        t,
        t.value
          .replace(
            new RegExp(` ?\\[${b.dataset.name.replace(/[.]/g, "\\.")}\\]`, "g"),
            "",
          )
          .trimStart(),
      );
  });
  document.addEventListener("input", (e) => {
    if (e.target.matches("textarea")) paint(e.target);
  });
  // Ahead of the page's own paste, which takes words alone.
  addEventListener(
    "paste",
    (e) => {
      const files = [...(e.clipboardData?.files || [])].filter((f) =>
        f.type.startsWith("image/"),
      );
      if (!files.length || shut()) return;
      const at = document.activeElement,
        t = at?.matches("textarea") && rowOf(at) ? at : target();
      if (!t) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      add(t, files);
    },
    true,
  );
  return {
    on(number, box, closed) {
      nn = number;
      target = box;
      shut = closed || shut;
    },
    // My words, each picture they name as its path: what a session reads.
    whole: (words) =>
      words.replace(
        NAMED,
        (_all, name) => `.claude/state/sessions/${nn}/sent/${name}`,
      ),
    // Each box's pictures, once 1100 drew the page or its words moved.
    draw() {
      for (const row of document.querySelectorAll(".att"))
        paint(row.parentNode.querySelector("textarea"));
    },
  };
})();
