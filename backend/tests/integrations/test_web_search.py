"""
Tests for web search: the pages come from the reply's citations, each once, in
order, with the model's short answer; OpenRouter is a stand-in.
"""

from app.integrations import web_search


def test_results_are_the_replys_citations_each_once(monkeypatch):
    sent = {}

    def post(path, payload):
        sent.update(payload)
        cite = lambda url, title: {"type": "url_citation", "url_citation": {"url": url, "title": title, "content": "passage"}}
        return {"choices": [{"message": {"content": "An answer.", "annotations": [
            cite("https://a.org", "A"), cite("https://b.org", "B"), cite("https://a.org", "A again"), {"type": "other"},
        ]}}]}

    monkeypatch.setattr(web_search, "post_to_openrouter", post)
    found = web_search.search_web("folding", 3, "some/model")
    assert sent["plugins"] == [{"id": "web", "max_results": 3}] and sent["model"] == "some/model"
    assert found == {"answer": "An answer.", "results": [
        {"title": "A", "url": "https://a.org", "excerpt": "passage"}, {"title": "B", "url": "https://b.org", "excerpt": "passage"}]}
