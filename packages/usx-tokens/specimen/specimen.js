/* Specimen toggle: ?flip=1&theme=dark pins state for screenshots. */
const q = new URLSearchParams(location.search);
const root = document.documentElement;
if (q.get("theme") === "dark" || q.get("theme") === "light")
  root.dataset.theme = q.get("theme");
const flipBtn = document.querySelector("[data-specimen-flip]");
const themeBtn = document.querySelector("[data-specimen-theme]");
const state = document.querySelector("[data-specimen-state]");
function paint() {
  const flip = root.dataset.uicoFlip === "on";
  flipBtn.setAttribute("aria-pressed", String(flip));
  flipBtn.textContent = flip ? "uico flip: on" : "uico flip: off";
  themeBtn.textContent =
    root.dataset.theme === "dark" ? "Theme: dark" : "Theme: light";
  state.textContent = flip
    ? "Flipped: uico OKLCH colours, uico border/radius, border-box."
    : "Current estate: USX hex tokens, content-box bridge.";
}
if (q.get("flip") === "1") root.dataset.uicoFlip = "on";
flipBtn.addEventListener("click", () => {
  if (root.dataset.uicoFlip === "on") delete root.dataset.uicoFlip;
  else root.dataset.uicoFlip = "on";
  paint();
});
themeBtn.addEventListener("click", () => {
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
  paint();
});
paint();
