"""
Tests for page text: the article's words when there is one, else the body's,
one paragraph a line, without scripts, menus or footers, cut to the limit.
"""

import httpx

from app.integrations.link_readers import page_text

PAGE = """<html><head><title>t</title><script>var x = 1;</script></head><body>
<nav>Home | About</nav>
<article><h1>Folding paper</h1><p>Paper folding is {long}</p><p>It is   very old.</p></article>
<footer>Copyright</footer></body></html>"""


def _serve(monkeypatch, html):
    monkeypatch.setattr(page_text, "fetch", lambda url: httpx.Response(200, text=html, headers={"content-type": "text/html"}))


def test_the_articles_words_one_paragraph_a_line(monkeypatch):
    _serve(monkeypatch, PAGE.format(long="an old craft. " * 20))
    text = page_text.read_page_text("https://example.com", 10_000)
    assert text.startswith("Folding paper\nPaper folding is an old craft.") and text.endswith("It is very old.")
    assert "var x" not in text and "Home" not in text and "Copyright" not in text
    assert len(page_text.read_page_text("https://example.com", 20)) == 20


def test_a_short_article_falls_back_to_the_body(monkeypatch):
    _serve(monkeypatch, "<body><p>Before</p><article>Tiny</article><footer>f</footer></body>")
    assert page_text.read_page_text("https://example.com", 1000) == "Before\nTiny"
