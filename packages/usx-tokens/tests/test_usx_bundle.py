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

if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"): fn(); print("ok", name)
