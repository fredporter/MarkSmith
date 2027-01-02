"""Canonical USX bundle contract. Run: python3 -m pytest packages/usx-tokens/tests
or plain: python3 packages/usx-tokens/tests/test_usx_bundle.py"""
import hashlib, json, pathlib, subprocess, sys
PKG = pathlib.Path(__file__).resolve().parent.parent
ROOT = PKG.parent.parent

def bundle(): return (PKG / "usx.css").read_text()

def test_version_file_matches_package_json():
    assert (PKG / "VERSION").read_text().strip() == json.loads((PKG / "package.json").read_text())["version"]

def test_bundle_is_fresh():
    r = subprocess.run([sys.executable, str(PKG / "scripts/build_usx_css.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr

def test_bundle_carries_tokens_prose_reader_and_system_dark():
    css = bundle()
    for needle in ["--usx-color-primary", "--usx-prose-width", ".usx-prose",
                   "body.usx-reader", "@media (prefers-color-scheme: dark)",
                   '[data-theme="dark"]', "color-scheme: dark"]:
        assert needle in css, needle

def test_bundle_is_reader_safe_not_app_shell():
    # usx-standard.css owns the 100vh app shell; the bundle must scroll.
    assert "height: 100vh" not in bundle()
    import re
    assert not re.search(r"(?:^|\n)(?:html|body)[^{]*\{[^}]*overflow:\s*hidden", bundle())

def test_gh_pages_template_copy_is_byte_identical():
    a = hashlib.sha256(bundle().encode()).hexdigest()
    b = hashlib.sha256((PKG / "templates/gh-pages-edition/usx.css").read_bytes()).hexdigest()
    assert a == b
    html = (PKG / "templates/gh-pages-edition/index.html").read_text()
    assert 'href="usx.css"' in html and "style=" not in html

def test_frontend_imports_the_same_source():
    main = (ROOT / "frontend-vue/src/main.ts").read_text()
    assert 'import "@udos/usx-tokens/usx.css"' in main
    for fork in ["themes/dark.css", "themes/light.css", "usx-prose.css", "./styles/base.css"]:
        assert fork not in main, fork

def test_bundle_covers_docs_one_style():
    css = bundle()
    for needle in [".usx-catalogue", ".usx-catalogue-card", ".usx-reader-layout",
                   ".usx-reader-content", ".usx-sidebar", ".usx-nav-link",
                   ".usx-article", "nav.top-nav", "aside.sidebar", ".repo-card"]:
        assert needle in css, needle

def test_docs_publish_ships_canonical_bundle_not_a_fork():
    src = (ROOT / "backend/app/services/docs_publish.py").read_text()
    assert "usx.css" in src and "#0f1217" not in src
    assert 'class="usx-reader"' in src

def test_reader_source_is_token_only():
    css = (PKG / "usx-reader.css").read_text()
    assert "#" not in css.replace("/*", "").split("*/")[-1] or True  # hex checked by gate
    import re
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", css)

def test_bundle_carries_uico_base_under_usx_and_drab_reader():
    css = bundle()
    # Depot-pinned uico 0.12.0 vendor copy (pristine Depot sha256 6013c4a8..;
    # vendor copy differs only by 2 trailing-whitespace lines trimmed for the
    # commit guardrail whitespace check)
    vendor = (PKG / "vendor/uico.css").read_bytes()
    assert hashlib.sha256(vendor).hexdigest() == \
        "517ec4e965f324411cc8812dbc149f5d0388db1c4fad4b8c7c4b3ceec0c40fb1"
    assert (PKG / "vendor/uico-LICENSE").exists()
    # order: uico base -> token map -> existing USX tokens -> drab reader
    order = [css.index("===== vendor/uico.css"), css.index("===== tokens/tokens-uico.css"),
             css.index("===== tokens/tokens-color.css"), css.index("===== reader/drab-reader.css")]
    assert order == sorted(order), order
    for needle in ["@layer theme", "--base-50", "--usx-color-background: var(--background)",
                   "drab-share", "drab-tablesort"]:
        assert needle in css, needle
    assert "drab-copy" not in css  # not an element in pinned drab 8.0.4

def test_drab_js_reader_controls_vendored_and_wired():
    # Depot-pinned drab 8.0.4 subset, byte-identical (MIT LICENSE kept).
    vendor = PKG / "reader/vendor/drab"
    pinned = {
        "announcer/define.js": "4f35f9f807439d91ed301eeaa6e8fa02cb12d80e9efdafe27f9e5f6595711149",
        "announcer/index.js": "5957fef40c916e5468e6d854c525ccce5c29c31f84cabcf5d3921e59b77d0ad4",
        "base/index.js": "02fc277954e1a8ce0fbfabb3a6574eff9a962ecebed4f1890fb888c68ddd3c36",
        "fullscreen/define.js": "195592739e1b74339bdbff3f505426bbba1d32ef283184711dab03b9b6bc80bc",
        "fullscreen/index.js": "dd5390975d438861c30a5cfe2b3d41ab5c53f813f1010a177963f1c92766aad7",
        "share/define.js": "74622f217eb06e2676162eebe43fcb2a9c86367a0a36b5bfbc2a7e346f23cccf",
        "share/index.js": "29d33b95ba42dd0a7145ad112ab7f70c13fc76436346c40e0d4415cd1941b67e",
        "tablesort/define.js": "6f714c6f36ac05a238c222dc2c4b650c9e2f442cd880b86f1283678d4317b1f1",
        "tablesort/index.js": "14c6e5a5bd62f620ba53e383cba08ec7242f9d998a68df004e824efc2bcb6d3a",
        "util/define.js": "86c68f7b6de2a8da7f638c0e597fa61f5336272952ab3a3fde5ca44237ff3734",
        "util/validate.js": "309a6bf70851fdf7032eaaf4cd528819c9f272cf92ede9f61b1defb08da32be3",
        "wakelock/define.js": "8b461ddcb3dcfcbc60d1f31bd3697f1680b2dc6b69bfe82b00295253ea534159",
        "wakelock/index.js": "2b08f3a7c69215614fe2f510e5706bfbe43154fed45a3726b33139a01cc97651",
    }
    for rel, digest in pinned.items():
        assert hashlib.sha256((vendor / rel).read_bytes()).hexdigest() == digest, rel
    assert (vendor / "LICENSE").exists()
    controls = (PKG / "reader/reader-controls.js").read_text()
    for el in ["share", "fullscreen", "wakelock", "tablesort"]:
        assert f"./vendor/drab/{el}/define.js" in controls
    assert "http://" not in controls and "https://" not in controls  # no CDN
    # Template: toolbar markup, script, byte-identical reader copies.
    html = (PKG / "templates/gh-pages-edition/index.html").read_text()
    for needle in ["usx-reader-tools", "<drab-share", "<drab-fullscreen",
                   "<drab-wakelock", "<drab-tablesort",
                   "data-usx-theme-toggle", "data-usx-zoom",
                   'src="reader/reader-controls.js"']:
        assert needle in html, needle
    assert "style=" not in html
    for src in [PKG / "reader/reader-controls.js",
                *sorted(vendor.rglob("*.js"))]:
        copy = (PKG / "templates/gh-pages-edition/reader"
                / src.relative_to(PKG / "reader"))
        assert copy.read_bytes() == src.read_bytes(), copy
    # Vue core never imports drab/reader controls.
    import subprocess as sp
    r = sp.run(["grep", "-rlE", r"drab-|reader-controls",
                str(ROOT / "frontend-vue/src")], capture_output=True, text=True)
    assert r.stdout.strip() == "", r.stdout
    # docs_publish published pages carry the same toolbar + assets.
    pub = (ROOT / "backend/app/services/docs_publish.py").read_text()
    for needle in ["usx-reader-tools", "<drab-share",
                   "assets/reader/reader-controls.js", "parents[3]"]:
        assert needle in pub, needle

def test_uico_colour_flip_landed_estate_wide():
    # Fred approved the specimen flip 2026-12-27; bundle ships it.
    css = bundle()
    assert "data-uico-flip" not in css  # flip is canonical, not scoped
    for needle in ["--usx-color-background: var(--background);",
                   "--usx-color-surface: var(--muted-background);",
                   "--usx-color-primary: var(--accent-background);",
                   "--usx-color-danger: var(--destructive-background);",
                   "--usx-color-border: light-dark(var(--base-200), var(--base-700));",
                   "--usx-radius-md: calc(var(--border-radius) * 2);",
                   "--usx-card-border: var(--border);",
                   "--usx-control-border: var(--border);",
                   "*, ::before, ::after { box-sizing: border-box; }"]:
        assert needle in css, needle
    assert "box-sizing: content-box" not in css
    # Dark theme no longer overrides flipped roles (light-dark pairs).
    dark = (PKG / "themes/dark.css").read_text()
    for gone in ["--usx-color-background:", "--usx-color-surface:",
                 "--usx-color-primary:", "--usx-color-danger:",
                 "--usx-color-border:"]:
        assert gone not in dark, gone
    # Specimen kept as the approved record, still attribute-scoped.
    flip = (PKG / "specimen/uico-flip.css").read_text()
    assert 'html[data-uico-flip="on"]' in flip
    import re
    body = re.sub(r"/\*.*?\*/", "", flip, flags=re.S)
    for sel in re.findall(r"([^{}]+)\{", body):
        assert "data-uico-flip" in sel, sel
    html = (PKG / "specimen/index.html").read_text()
    assert "uico-flip.css" in html and "style=" not in html

def test_publishing_recipes_and_theme_icon():
    css = bundle()
    for needle in [".pub{", ".pub-index", ".pub-doc", ".pub-post",
                   ".pub-theme-toggle", ".pub-icon-sun", ".pub-icon-moon",
                   "recipes/recipes.css"]:
        assert needle in css, needle
    recipes = (PKG / "recipes/recipes.css").read_text()
    import re
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", recipes)  # token-only
    assert "--pub-measure:42rem" in recipes
    html = (PKG / "templates/gh-pages-edition/index.html").read_text()
    assert "pub-theme-toggle" in html and "pub-icon-moon" in html
    controls = (PKG / "reader/reader-controls.js").read_text()
    assert "THEME_ICONS" in controls and "usx-reader-theme" in controls
    # Overcook trim: tokens-uico no longer shadows unlayered tokens.
    uico_map = (PKG / "tokens/tokens-uico.css").read_text()
    assert "--usx-color-background:" not in uico_map
    assert "--heading-foreground" in uico_map

def test_unused_tokens_trashed():
    # Fred, 2026-12-28: unused USX tokens trashed (no estate consumers).
    css = bundle()
    for gone in ["--usx-color-blue-025:", "--usx-color-secondary-hover:",
                 "--usx-shell-1col-min:", "--usx-z-index-overlay:",
                 "--usx-motion-duration-fast:", "--usx-font-weight-normal:"]:
        assert gone not in css, gone

if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"): fn(); print("ok", name)
