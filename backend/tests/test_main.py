"""
Tests for main.py: how the app sends its replies (gzipped when the client
accepts it, as the studio's large lists and the assistant server's are).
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



def test_the_assistant_servers_replies_are_gzipped_and_still_read(running_client):
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    headers = {
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-06-18",
        "Accept-Encoding": "gzip",
    }
    response = running_client.post("/mcp", json=body, headers=headers)
    assert response.status_code == 200
    assert response.headers["content-encoding"] == "gzip"
    assert any(tool["name"] == "list_boards" for tool in response.json()["result"]["tools"])
