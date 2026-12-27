# Vendored drab 8.0.4 (subset) — Depot-pinned, do not edit

Ross Robino drab, MIT (`LICENSE` alongside), zero-dependency custom
elements. Byte-identical copies of `dist/` files from the Depot pin
`~/Code/Depot/drab/drab-8.0.4.tgz` (sha256-pinned in
`../../tests/test_usx_bundle.py`). Published/Documentation reader
templates only — never Vue core surfaces.

Subset: `share`, `fullscreen`, `wakelock`, `tablesort` (+ `base`,
`announcer`, `util` they import). Editor/tabs/contextmenu/intersect/
prefetch stay unvendored until a reader surface needs them.

Bump = new Depot pin first (diff, re-hash, element list), then re-copy
here, update test hashes, USX gate, light/dark reader screenshots.
No CDN runtime, ever. Approved-by: Fred, 2026-12-27.
