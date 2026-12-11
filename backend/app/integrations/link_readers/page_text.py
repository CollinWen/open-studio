"""
Page text: the readable words of a web page (its article, or else its main
part, or else its body), without scripts, styles, menus or footers, for an
assistant reading a page through the studio's read add-on. Plain Python, no
browser: pages that only draw their words with scripts give little back.

Not here: a link's title, author and summary (read_link.py and the readers).
"""

from html.parser import HTMLParser

from app.integrations.link_readers.link_details import LinkReadError
from app.integrations.link_readers.web_fetch import fetch

SKIPPED = {"script", "style", "noscript", "template", "svg", "nav", "header", "footer", "aside", "form"}
# Tags that end a line of text.
BLOCKS = {"p", "div", "section", "article", "main", "li", "br", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "blockquote"}
VOID = {"br", "img", "hr", "meta", "link", "input", "source", "wbr", "area", "col", "embed", "track"}


def read_page_text(url: str, limit: int) -> str:
    """Up to `limit` characters of the page's words, one paragraph a line."""
    response = fetch(url)
    if response.status_code >= 400:
        raise LinkReadError(f"That page didn't load (status {response.status_code}).")
    if "html" not in response.headers.get("content-type", "html"):
        return response.text[:limit]
    parser = _TextParser()
    parser.feed(response.text)
    return parser.best_text()[:limit]


class _TextParser(HTMLParser):
    """Collects the words in <article>, <main> and <body> apart, skipping what isn't reading."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: dict[str, list[str]] = {"article": [], "main": [], "body": []}
        self.inside: dict[str, int] = {"article": 0, "main": 0, "body": 0}
        self.skipping = 0

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            if tag == "br":
                self._add("\n")
            return
        if tag in SKIPPED:
            self.skipping += 1
        if tag in self.inside:
            self.inside[tag] += 1
        if tag in BLOCKS:
            self._add("\n")

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if tag in SKIPPED and self.skipping:
            self.skipping -= 1
        if tag in self.inside and self.inside[tag]:
            self.inside[tag] -= 1
        if tag in BLOCKS:
            self._add("\n")

    def handle_data(self, data):
        if not self.skipping:
            self._add(data)

    def _add(self, text: str) -> None:
        for part, depth in self.inside.items():
            if depth:
                self.parts[part].append(text)

    def best_text(self) -> str:
        for part in ("article", "main", "body"):
            lines = (" ".join(line.split()) for line in "".join(self.parts[part]).split("\n"))
            text = "\n".join(line for line in lines if line)
            if len(text) > 200 or part == "body":
                return text
        return ""
