# uico colour-flip specimen (preview only)

Open `index.html` (file:// works). Toggle **uico flip** and **Theme**,
or pin state for screenshots: `index.html?flip=1&theme=dark`.

- Current = canonical `../usx.css` as shipped (USX hex tokens,
  content-box bridge in `tokens/tokens-uico.css`).
- Flipped = `uico-flip.css` scoped under `html[data-uico-flip="on"]`:
  uico OKLCH colour/border/radius seeds + border-box. Nothing outside
  this page imports the flip layer; the estate is NOT flipped.
- Approving the flip is a Fred/Codex call: retire the bridges, let the
  layered token map win, USX gate + light/dark screenshots per surface.
