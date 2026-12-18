"""
Tests for main.py: how the app sends its replies (gzipped when the client
accepts it, as the studio's large lists are).
"""

from conftest import OWNER_HEADERS


def test_a_large_list_is_sent_gzipped_to_a_client_that_accepts_it(client):
    for number in range(40):
        body = {"board": "home", "title": f"entry {number}", "description": "why it's here, in a sentence or two"}
        assert client.post("/api/entries", json=body, headers=OWNER_HEADERS).status_code == 200

    zipped = client.get("/api/entries", headers={**OWNER_HEADERS, "Accept-Encoding": "gzip"})
    assert zipped.status_code == 200
    assert zipped.headers["content-encoding"] == "gzip"
    assert len(zipped.json()) >= 40

    plain = client.get("/api/entries", headers={**OWNER_HEADERS, "Accept-Encoding": "identity"})
    assert "content-encoding" not in plain.headers
    assert plain.json() == zipped.json()

