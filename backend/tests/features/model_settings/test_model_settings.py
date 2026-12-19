"""
Tests for model settings: only the owner sees and picks models; a pick is
used at once and an empty one goes back to the default; a model OpenRouter
doesn't offer is refused when its live list is known; a new embedding model
queues entries to be read again; and the runs model reaches Pi's start line.
"""

from conftest import OWNER_HEADERS, SCOUT_HEADERS

from app.config import settings
from app.features.model_settings import model_catalog, service
from app.features.model_settings.current_models import model_for
from app.features.runs import pi_setup


def _job(client, name: str) -> dict:
    jobs = client.get("/api/model-settings", headers=OWNER_HEADERS).json()
    return next(job for job in jobs if job["job"] == name)


def test_only_the_owner_sees_and_picks_models(client):
    assert client.get("/api/model-settings").status_code == 401
    assert client.get("/api/model-settings", headers=SCOUT_HEADERS).status_code in (401, 403)
    assert client.put("/api/model-settings/tags", json={"model": "x/y"}, headers=SCOUT_HEADERS).status_code in (401, 403)
    names = [job["job"] for job in client.get("/api/model-settings", headers=OWNER_HEADERS).json()]
    assert names == ["tags", "skills", "pictures", "embeddings", "runs", "texting", "voice"]


def test_a_pick_is_used_and_empty_goes_back_to_the_default(client):
    tags = _job(client, "tags")
    assert tags["model"] == settings.tag_model and not tags["picked"]
    assert any(choice["common"] for choice in tags["choices"])

    picked = client.put("/api/model-settings/tags", json={"model": "openai/gpt-4o-mini"}, headers=OWNER_HEADERS)
    assert picked.json()["model"] == "openai/gpt-4o-mini" and picked.json()["picked"]
    assert model_for("tags") == "openai/gpt-4o-mini"

    client.put("/api/model-settings/tags", json={"model": ""}, headers=OWNER_HEADERS)
    assert model_for("tags") == settings.tag_model
    assert client.put("/api/model-settings/nothing", json={"model": "a/b"}, headers=OWNER_HEADERS).status_code == 404


def test_a_model_openrouter_does_not_offer_is_refused(client, monkeypatch):
    monkeypatch.setattr(model_catalog, "models_for", lambda needs: ([("good/model", "Good")], True))
    refused = client.put("/api/model-settings/pictures", json={"model": "made/up"}, headers=OWNER_HEADERS)
    assert refused.status_code == 400
    assert client.put("/api/model-settings/pictures", json={"model": "good/model"}, headers=OWNER_HEADERS).status_code == 200
    client.put("/api/model-settings/pictures", json={"model": ""}, headers=OWNER_HEADERS)


def test_a_new_embedding_model_reads_entries_again(client, monkeypatch):
    queued = []
    monkeypatch.setattr(service.entries_service, "read_all_entries_again", lambda db, only_missing: queued.append(only_missing))
    client.put("/api/model-settings/embeddings", json={"model": "openai/text-embedding-3-large"}, headers=OWNER_HEADERS)
    assert queued == [True]
    client.put("/api/model-settings/embeddings", json={"model": "openai/text-embedding-3-large"}, headers=OWNER_HEADERS)
    assert queued == [True]
    client.put("/api/model-settings/embeddings", json={"model": ""}, headers=OWNER_HEADERS)


def test_the_runs_model_reaches_pi():
    assert "--model" not in pi_setup.start_command("p.md", "https://x/mcp", [])
    line = pi_setup.start_command("p.md", "https://x/mcp", [], "anthropic/claude-haiku-5.5")
    assert "--provider openrouter --model anthropic/claude-haiku-5.5" in line
