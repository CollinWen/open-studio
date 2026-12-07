"""
Tests for the model catalog: each kind of job gets only the models that can
do it, common ones first; without OpenRouter's list, only the common ones.
"""

from app.features.model_settings import model_catalog

CHAT = [
    {"id": "z/plain", "name": "Plain", "architecture": {"input_modalities": ["text"], "output_modalities": ["text"]}},
    {"id": "openai/gpt-4o-mini", "name": "Mini", "architecture": {"input_modalities": ["text", "image"]},
     "supported_parameters": ["tools"]},
    {"id": "a/painter", "name": "Painter", "architecture": {"input_modalities": ["text"], "output_modalities": ["image"]}},
]


def test_each_job_gets_the_models_that_can_do_it(monkeypatch):
    monkeypatch.setattr(model_catalog, "_fetch_lists", lambda: (CHAT, [("openai/text-embedding-3-small", "Small")]))
    text, live = model_catalog.models_for("text")
    assert live and [model for model, _ in text] == ["openai/gpt-4o-mini", "z/plain"]
    assert [model for model, _ in model_catalog.models_for("vision")[0]] == ["openai/gpt-4o-mini"]
    assert [model for model, _ in model_catalog.models_for("tools")[0]] == ["openai/gpt-4o-mini"]
    assert model_catalog.models_for("embedding")[0] == [("openai/text-embedding-3-small", "Small")]


def test_without_openrouter_only_the_common_ones(monkeypatch):
    monkeypatch.setattr(model_catalog, "_fetch_lists", lambda: (None, None))
    choices, live = model_catalog.models_for("embedding")
    assert not live and [model for model, _ in choices] == model_catalog.COMMON["embedding"]


def test_a_failed_read_is_not_tried_again_at_once(monkeypatch):
    calls = []
    monkeypatch.setattr(model_catalog, "_read", lambda path: calls.append(path))
    model_catalog.forget_kept_lists()
    model_catalog.models_for("text")
    model_catalog.models_for("vision")
    assert calls == ["/models", "/embeddings/models"]
    model_catalog.forget_kept_lists()
