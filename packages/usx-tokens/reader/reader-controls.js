/* reader-controls.js — published/Documentation reader controls.
   Approved-by: Fred, 2026-12-27 (Ross adoption continue).

   drab 8.0.4 (Depot-pinned, vendored under ./vendor/drab, MIT) supplies
   share / fullscreen / wakelock / tablesort custom elements. drab has
   no theme or zoom element, so those two are small USX-owned controls
   here: theme pins data-theme on <html> (bundle contract), zoom sets
   the --usx-reader-zoom custom property (drab-reader.css scales the
   root font-size, rem tokens follow). No inline styles authored, no
   CDN, reader templates only — never imported by Vue core. */

import "./vendor/drab/share/define.js";
import "./vendor/drab/fullscreen/define.js";
import "./vendor/drab/wakelock/define.js";
import "./vendor/drab/tablesort/define.js";

const root = document.documentElement;
const store = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) {
    try {
      if (value === null) localStorage.removeItem(key);
      else localStorage.setItem(key, value);
    } catch { /* private mode: controls still work for the session */ }
  },
};

/* Share defaults: page URL + title unless the template set its own. */
for (const el of document.querySelectorAll("drab-share")) {
  if (!el.hasAttribute("url") && !el.hasAttribute("text"))
    el.setAttribute("url", location.href);
  if (!el.hasAttribute("share-title"))
    el.setAttribute("share-title", document.title);
}

/* WakeLock pressed state mirrors drab's `locked` attribute. */
for (const el of document.querySelectorAll("drab-wakelock")) {
  const btn = el.querySelector("[data-trigger]");
  if (!btn) continue;
  const sync = () =>
    btn.setAttribute("aria-pressed", String(el.hasAttribute("locked")));
  new MutationObserver(sync).observe(el, { attributes: true,
    attributeFilter: ["locked"] });
  sync();
}

const THEME_ICONS = "<svg class=\"pub-icon-moon\" viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M20 13.5A8.5 8.5 0 1 1 10.5 4a7 7 0 0 0 9.5 9.5z\"/></svg><svg class=\"pub-icon-sun\" viewBox=\"0 0 24 24\" aria-hidden=\"true\"><circle cx=\"12\" cy=\"12\" r=\"4\"/><path d=\"M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4\"/></svg>";
/* Theme toggle (icon: moon in light, sun in dark): effective dark = pinned dark, or system dark unpinned. */
const themeBtn = document.querySelector("[data-usx-theme-toggle]");
const systemDark = matchMedia("(prefers-color-scheme: dark)");
const effectiveDark = () =>
  root.dataset.theme === "dark" ||
  (root.dataset.theme !== "light" && systemDark.matches);
function paintTheme() {
  if (!themeBtn) return;
  const dark = effectiveDark();
  themeBtn.setAttribute("aria-pressed", String(dark));
  if (!themeBtn.querySelector("svg")) themeBtn.innerHTML = THEME_ICONS;
  themeBtn.setAttribute("aria-label",
    dark ? "Switch to light theme" : "Switch to dark theme");
}
const savedTheme = store.get("usx-reader-theme");
if (savedTheme === "light" || savedTheme === "dark")
  root.dataset.theme = savedTheme;
paintTheme();
systemDark.addEventListener?.("change", paintTheme);
themeBtn?.addEventListener("click", () => {
  root.dataset.theme = effectiveDark() ? "light" : "dark";
  store.set("usx-reader-theme", root.dataset.theme);
  paintTheme();
});

/* Zoom: stepped root scale, persisted, resettable. */
const ZOOMS = [0.875, 1, 1.125, 1.25, 1.5];
let zoomAt = ZOOMS.indexOf(Number(store.get("usx-reader-zoom")));
if (zoomAt < 0) zoomAt = ZOOMS.indexOf(1);
function paintZoom() {
  root.style.setProperty("--usx-reader-zoom", String(ZOOMS[zoomAt]));
  store.set("usx-reader-zoom",
    ZOOMS[zoomAt] === 1 ? null : String(ZOOMS[zoomAt]));
}
paintZoom();
for (const btn of document.querySelectorAll("[data-usx-zoom]")) {
  btn.addEventListener("click", () => {
    const step = Number(btn.dataset.usxZoom);
    zoomAt = step === 0 ? ZOOMS.indexOf(1)
      : Math.min(ZOOMS.length - 1, Math.max(0, zoomAt + step));
    paintZoom();
  });
}
