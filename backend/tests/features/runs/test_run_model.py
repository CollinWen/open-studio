"""
Tests for which model a run uses: the one picked for it, else its assistant's own, else the
studio's for runs; and who may pick (only the owner, only models OpenRouter offers).
"""

import uuid

import pytest

from app.features.model_settings import model_catalog
from conftest import OWNER_HEADERS


@pytest.fixture
def assistant(client):
    name = f"model-{uuid.uuid4().hex[:6]}"
    assert client.post("/api/assistants", json={"name": name}, headers=OWNER_HEADERS).status_code < 300
    yield name
    client.put("/api/model-settings/runs", json={"model": ""}, headers=OWNER_HEADERS)
    client.delete(f"/api/assistants/{name}", headers=OWNER_HEADERS)


def _issue(client, assistant, **more):
    return client.post("/api/runs", json={"assistant": assistant, "boards": ["*"], **more}, headers=OWNER_HEADERS)


def _give(client, assistant, model):
    return client.patch(f"/api/assistants/{assistant}", json={"model": model}, headers=OWNER_HEADERS)


def test_a_run_uses_its_own_pick_then_its_assistants_then_the_studios(client, assistant):
    assert _issue(client, assistant).json()["run"]["model"] == ""
    client.put("/api/model-settings/runs", json={"model": "studio/one"}, headers=OWNER_HEADERS)
    assert _issue(client, assistant).json()["run"]["model"] == "studio/one"
    assert _give(client, assistant, " own/one ").json()["model"] == "own/one"
    kit = _issue(client, assistant).json()
    assert kit["run"]["model"] == "own/one"
    script = client.get("/api/runs/current/sandbox.sh", headers={"Authorization": f"Bearer {kit['token']}"}).text
    assert "--model own/one" in script
    assert _issue(client, assistant, model="just/this").json()["run"]["model"] == "just/this"
    _give(client, assistant, "")
    assert _issue(client, assistant).json()["run"]["model"] == "studio/one"


def test_a_model_openrouter_does_not_offer_is_refused(client, assistant, monkeypatch):
    monkeypatch.setattr(model_catalog, "models_for", lambda needs: ([("good/model", "Good")], True))
    assert _give(client, assistant, "made/up").status_code == 422
    assert _issue(client, assistant, model="made/up").status_code == 403
    assert _give(client, assistant, "good/model").status_code == 200


def test_a_lead_cannot_set_a_model():
    from app.features.assistants.schemas import LeadChange

    assert "model" not in LeadChange.model_fields
