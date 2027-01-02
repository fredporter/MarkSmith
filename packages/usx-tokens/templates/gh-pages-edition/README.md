# GitHub Pages edition template

Copy this folder to the Pages repo/branch root (or a subfolder per edition).
`usx.css` is the canonical USX stylesheet — byte-identical to MarkSmith
`packages/usx-tokens/usx.css` and `~/Public/assets/usx/usx.css`, versioned in
`../../VERSION`, sha256-pinned in `~/Code/Depot/usx/`. Never edit the copy:
rebuild with `python3 packages/usx-tokens/scripts/build_usx_css.py` and re-copy.
Theme: light default, system dark via `prefers-color-scheme`, or pin
`data-theme="light"|"dark"` on `<html>`. `.nojekyll` keeps Pages from
processing the edition. See `docs/USX-STYLESHEET.md`.

Reader controls: `reader/` is a byte-identical copy of
`packages/usx-tokens/reader/` JS (drab 8.0.4 vendored subset, MIT, plus
USX theme/zoom) synced by `scripts/build_usx_css.py` — never edit the
copy. The toolbar in `index.html` (share / fullscreen / keep-awake /
theme / zoom) and `<drab-tablesort>` tables are the opt-in markup;
delete the toolbar + script tag for a controls-free edition.
