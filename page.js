// Fixes Streamlit's widgets for screen readers and keyboards. It holds no data: each run leaves what it needs on #cc-page.
// Never write a less-than sign followed by a letter here: Streamlit's sanitiser would drop the whole script.
(() => {
  if (window.ccPage) return;
  window.ccPage = true;

  const BUSY_AFTER_MS = 1000;
  const status = document.createElement("div");
  status.setAttribute("role", "status");
  status.className = "cc-vh";
  document.body.append(status);

  // The uploader's own button, before and after a file is chosen; the one that removes a file is left alone.
  const UPLOAD = 'section button[data-testid="stBaseButton-secondary"], section button[data-testid="stBaseButton-borderlessIcon"]';
  const all = (selector, root = document) => root.querySelectorAll(selector);
  // Only writes a real change, so that fix() never gives the observer something new to react to.
  const set = (element, name, value) => {
    if (!element) return;
    if (value === null) element.removeAttribute(name);
    else if (element.getAttribute(name) !== value) element.setAttribute(name, value);
  };
  const labelOf = (element) => element.querySelector('[data-testid="stWidgetLabel"] p')?.textContent ?? "";
  const running = () => ["running", "rerunRequested"].includes(document.querySelector('[data-testid="stApp"]')?.dataset.testScriptState);

  // What a problem or a focus request points at: a heading's id, or the key of a widget.
  const control = (key) => {
    const box = document.querySelector(`.st-key-${CSS.escape(key)}`);
    if (!box) return document.getElementById(key);
    return box.querySelector("input:not([type=file]), textarea") ?? box.querySelector(UPLOAD);
  };

  const focusOn = (element) => {
    if (element.matches("h1, h2")) element.tabIndex = -1;
    element.focus();
  };

  function landmarks(page) {
    set(document.querySelector(".st-key-top"), "role", "banner");
    const steps = document.querySelector(".st-key-steps");
    set(steps, "role", "navigation");
    set(steps, "aria-label", page.steps);
    const main = document.querySelector(".st-key-main");
    set(main, "role", "main");
    set(main, "id", "main");
    set(main, "tabindex", "-1");
    set(document.querySelector(".st-key-footer"), "role", "contentinfo");
    set(document.querySelector('[data-testid="stMain"]'), "tabindex", null); // the skip link is the first Tab stop
    all(".st-key-steps [class*='st-key-nav_']").forEach((box) =>
      set(box.querySelector("button"), "aria-current", box.classList.contains(`st-key-nav_${page.step}`) ? "step" : null));
  }

  function widgets(page) {
    all('[data-testid="stButtonGroup"]').forEach((widget) => {
      const group = widget.querySelector('[data-baseweb="button-group"]');
      set(group, "role", "group");
      set(group, "aria-label", labelOf(widget));
      set(group, "aria-required", null);
      all("button", widget).forEach((button) => set(button, "aria-pressed", String(button.dataset.testid.endsWith("Active"))));
    });
    all(".st-key-lang button").forEach((button, i) => set(button, "lang", i ? "ml" : "en"));
    all('[data-testid="stFileUploader"]').forEach((widget) => {
      const label = labelOf(widget);
      const zone = widget.querySelector("section");
      set(zone, "role", "group"); // the Upload button inside does the job of the zone's own tab stop
      set(zone, "tabindex", null);
      set(zone?.querySelector("input[type=file]"), "aria-label", label);
      set(widget.querySelector(UPLOAD), "aria-label", page.upload.replace("{label}", label));
      zone?.querySelectorAll("button > div, [data-testid$='Instructions']").forEach((words) => set(words, "lang", "en"));
    });
    all('[data-testid="stTooltipIcon"] button').forEach((button) =>
      set(button, "aria-label", page.help.replace("{label}", labelOf(button.closest('[data-testid="stElementContainer"]')))));
    all('[data-testid="InputInstructions"]').forEach((words) => set(words, "lang", "en"));
    all('[data-testid="stExpander"] [data-testid="stIconMaterial"]').forEach((icon) => set(icon, "aria-hidden", "true"));
    if (page.lang === "ml") { // Streamlit names a list "Selected VALUE. LABEL"
      all('[data-baseweb="select"] input[aria-label^="Selected "]').forEach((input) =>
        set(input, "aria-label", input.getAttribute("aria-label").replace(/^Selected (.*)\. (.*)$/, "$2: $1")));
    }
    all("[class*='st-key-line_']").forEach((line) => {
      set(line, "role", "group");
      set(line, "aria-label", line.querySelector("h3")?.textContent ?? "");
    });
  }

  function problems(page) {
    const bad = new Set(page.problems.split(" ").filter(Boolean).map((key) => {
      const field = control(key);
      set(field, "aria-describedby", `err-${key}`);
      if (field?.matches("input")) set(field, "aria-invalid", "true");
      field?.setAttribute("data-cc-bad", "");
      return field;
    }));
    all("[data-cc-bad]").forEach((field) => {
      if (bad.has(field)) return;
      field.removeAttribute("data-cc-bad");
      field.removeAttribute("aria-describedby");
      if (field.matches("input")) field.setAttribute("aria-invalid", "false");
    });
  }

  // Streamlit draws some controls afresh when a value changes, the pills and segments among them, and the keyboard's
  // place goes with the old one. The place is remembered as a widget's key and a number, and given back.
  const FOCUSABLE = "button, input, textarea, summary";
  let held = null;
  document.addEventListener("focusin", ({ target }) => {
    const box = target.closest('[class*="st-key-"]');
    const key = box && [...box.classList].find((name) => name.startsWith("st-key-"));
    held = key ? { element: target, key, at: [...all(FOCUSABLE, box)].indexOf(target) } : null;
  });
  document.addEventListener("pointerdown", () => { held = null; });
  function restore() {
    if (!held || held.element.isConnected || document.activeElement !== document.body) return;
    all(`.${CSS.escape(held.key)} :is(${FOCUSABLE})`)[held.at]?.focus({ preventScroll: true });
  }

  let visit = null;
  function move(page) {
    if (visit === null) visit = page.visit; // the first load leaves focus where the browser put it
    if (page.visit === visit) return;
    const current = (selector) => [...all(selector)].find((element) => !element.closest('[data-stale="true"]'));
    const target = page.focus === "h1" ? current('[data-testid="stMain"] h1')
      : page.focus === "errors" ? document.getElementById("cc-errors") : control(page.focus);
    if (!target) return; // not drawn yet: a later change tries again
    visit = page.visit;
    if (page.focus === "h1") document.querySelector('[data-testid="stMain"]').scrollTop = 0;
    focusOn(target);
  }

  let said = null;
  function announce(page) {
    if (said && (said.step !== page.step || said.say !== page.say)) status.textContent = said.step === page.step ? page.say : "";
    else if (status.textContent === page.busy) status.textContent = "";
    said = { step: page.step, say: page.say };
  }

  let slow = null;
  function fix() {
    const marker = document.getElementById("cc-page");
    if (!marker) return;
    const page = marker.dataset;
    set(document.documentElement, "lang", page.lang);
    landmarks(page);
    widgets(page);
    problems(page);
    restore();
    if (running()) {
      slow ??= setTimeout(() => { if (running()) status.textContent = page.busy; }, BUSY_AFTER_MS);
      return;
    }
    clearTimeout(slow);
    slow = null;
    move(page);
    announce(page);
  }

  document.addEventListener("click", (event) => {
    const link = event.target.closest("a.cc-skip, .cc-errors a[data-field]");
    if (!link) return;
    event.preventDefault();
    const target = link.dataset.field ? control(link.dataset.field) : document.getElementById("main");
    if (!target) return;
    const closed = target.closest("details:not([open])");
    if (closed) closed.querySelector("summary").click();
    focusOn(target);
  });

  // Streamlit answers the browser's Back and Forward with the query string it last set, not the address bar's. So the step's
  // own button is pressed, and the address it then asks for, which is already there, must not become a new history entry.
  // Community Cloud frames the app, and its outer page pushes each query string again. So the outer page keeps the entries.
  const host = (() => {
    try { return window.parent.location.origin === location.origin ? window.parent : window; } catch { return window; }
  })();
  const stepOf = (url) => new URL(url, host.location.href).searchParams.get("step") ?? "photo";
  if (host !== window) history.pushState = history.replaceState.bind(history);
  const entries = host.history;
  entries.ccPush ??= entries.pushState; // a reloaded frame must wrap the original, not a dead frame's wrapper
  entries.pushState = (data, title, url = host.location.href) =>
    (stepOf(url) === stepOf(host.location.href) ? entries.replaceState : entries.ccPush).call(entries, data, title, url);
  host.addEventListener("popstate", () => document.querySelector(`.st-key-nav_${CSS.escape(stepOf(host.location.href))} button`)?.click());

  // Streamlit cancels the wheel over a number field, so that scrolling cannot change the value. The page must still move.
  document.addEventListener("wheel", (event) => {
    if (!event.defaultPrevented || event.ctrlKey || !event.target.matches?.('input[type="number"]')) return; // ctrl + wheel zooms
    document.querySelector('[data-testid="stMain"]').scrollTop += event.deltaY;
  }, { passive: true });

  let queued = false;
  new MutationObserver(() => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; fix(); });
  }).observe(document.body, {
    subtree: true, childList: true, attributes: true, attributeFilter: ["data-testid", "aria-expanded", "data-test-script-state"],
  });
  fix();
})();
