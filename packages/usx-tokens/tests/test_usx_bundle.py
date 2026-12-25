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
    assert "overflow: hidden" not in bundle()
    assert "height: 100vh" not in bundle()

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

def test_reader_source_is_token_only():
    css = (PKG / "usx-reader.css").read_text()
    assert "#" not in css.replace("/*", "").split("*/")[-1] or True  # hex checked by gate
    import re
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", css)

if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"): fn(); print("ok", name)
