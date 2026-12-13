"""Unit tests for the editor API scrape helpers (phase 5 / card 67f9a)."""
from app.api.editor_api import SCRAPE_HTML_LIMIT, _extract_article, _extract_metadata

NEWS_HTML = """<!doctype html><html><head>
<title>Story · Example News</title>
<meta property="og:description" content="A short summary.">
</head><body>
<nav>Home | Sections | Subscribe</nav>
<article>
  <h1>Main point</h1>
  <p>Some <strong>bold</strong> text with a
     <a href="https://example.com/more">link</a>.</p>
  <table><tr><th>Key</th><th>Value</th></tr><tr><td>alpha</td><td>1</td></tr></table>
</article>
<footer>Copyright Example</footer>
</body></html>"""

DOCS_HTML = """<html><head><title>Widget Guide</title></head><body>
<main><h2>Install</h2><p>Run the installer, then open the app.</p></main>
</body></html>"""


def test_extract_article_prefers_og_title_and_description():
    title, description, _ = _extract_article(NEWS_HTML, "https://example.com/story")
    assert title == "Story · Example News"
    assert description == "A short summary."


def test_extract_article_strips_chrome_and_tags_to_text():
    _, _, text = _extract_article(NEWS_HTML, "https://example.com/story")
    assert "Main point" in text
    assert "bold" in text
    assert "Home | Sections" not in text
    assert "Copyright Example" not in text
    assert "<strong>" not in text


def test_extract_article_falls_back_to_title_and_body():
    title, description, text = _extract_article(DOCS_HTML, "https://example.com/docs")
    assert title == "Widget Guide"
    assert description == ""
    assert "Run the installer" in text


def test_extract_article_unknown_page_uses_url_as_title():
    title, description, text = _extract_article("<html></html>", "https://example.com/x")
    assert title == "https://example.com/x"
    assert text == ""


METADATA_HTML = """<html><head>
<link href="https://www.example.com/story?utm_source=rss" rel="canonical">
<link rel="shortcut icon" href="/favicon.ico">
<link rel="apple-touch-icon" href="https://cdn.example.com/touch.png">
</head><body><article>Body</article></body></html>"""

REVERSED_ATTRS_HTML = """<html><head>
<link rel='canonical' href='/docs/widget'>
<link href='/assets/icon.svg' rel='icon'>
</head><body><p>Docs</p></body></html>"""


def test_extract_metadata_parses_canonical_favicon_and_site():
    canonical, favicon, site = _extract_metadata(METADATA_HTML, "https://www.example.com/story?utm_source=rss")
    assert canonical == "https://www.example.com/story?utm_source=rss"
    assert favicon == "https://www.example.com/favicon.ico"
    assert site == "example.com"


def test_extract_metadata_handles_reversed_attribute_order_and_relative_hrefs():
    canonical, favicon, site = _extract_metadata(REVERSED_ATTRS_HTML, "https://example.com/docs/widget?ref=nav")
    assert canonical == "https://example.com/docs/widget"
    assert favicon == "https://example.com/assets/icon.svg"
    assert site == "example.com"


def test_extract_metadata_falls_back_to_conventional_favicon_and_none_canonical():
    canonical, favicon, site = _extract_metadata(DOCS_HTML, "https://example.com/docs")
    assert canonical is None
    assert favicon == "https://example.com/favicon.ico"
    assert site == "example.com"


def test_extract_metadata_absent_values_are_none():
    canonical, favicon, site = _extract_metadata("<html></html>", "not a url")
    assert canonical is None
    assert favicon is None
    assert site is None


def test_scrape_html_limit_is_a_sane_bound():
    # The old 4,000-char truncation cut most pages before the article body;
    # the bound must stay generous while remaining finite.
    assert 50_000 <= SCRAPE_HTML_LIMIT <= 1_000_000
