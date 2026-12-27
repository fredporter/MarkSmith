# uico colour-flip specimen (landed)

Open `index.html` (file:// works). Toggle **uico flip** and **Theme**,
or pin state for screenshots: `index.html?flip=1&theme=dark`.

- This page previewed the estate flip to uico colours + border-box;
  Fred approved 2026-12-27 and it landed: `tokens/tokens-color.css`,
  `tokens/tokens-components.css`, `tokens/tokens-elements.css` seed
  the flipped roles from uico vars, `themes/dark.css` dropped its
  overrides for them (light-dark() pairs), and `tokens-uico.css`
  states border-box unlayered. USX 3.6.0.
- The toggle now re-applies the same values the canonical bundle
  already ships — both states should render identically. Any visible
  difference is a flip regression to fix in the tokens, not here.
- Unflipped by design (no uico equivalent): secondary / success /
  warning / info / accent roles keep Bootstrap 6 stops.
