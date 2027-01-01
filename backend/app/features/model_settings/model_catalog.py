"""
Model catalog: the models on OpenRouter that can do each kind of job (text,
vision, audio, embedding, tools), for the settings page's pick lists. A few common
ones come first; the rest of OpenRouter's live list follows.

The live list is fetched from OpenRouter's public lists and kept for an hour
(a failed read is tried again after five minutes), only when the studio has
an OpenRouter key (without one no model runs anyway, and tests never reach
OpenRouter). If OpenRouter can't be reached, the common ones alone are
offered and any model id is accepted.
Used by model_settings/service.py, and by assistants/service.py and runs/service.py to
check a model picked for one assistant or one run.
"""

import logging
import threading
import time

from app.integrations.openrouter_http import get_from_openrouter, is_configured

log = logging.getLogger(__name__)

MODEL_ID_MAX_LENGTH = 200
KEEP_SECONDS = 3600
# After a failed read, wait this long before trying OpenRouter again, so the settings page
# doesn't wait on a dead connection every time it opens.
RETRY_SECONDS = 300


class ModelNotOfferedError(Exception):
    """OpenRouter doesn't offer that model for this job."""


# A short list per kind, shown first. Picked for being cheap, quick and widely used.
COMMON: dict[str, list[str]] = {
    "text": [
        "z-ai/glm-5.3-flash",
        "google/gemini-2.5-flash-lite",
        "openai/gpt-4o-mini",
        "anthropic/claude-haiku-5.5",
        "deepseek/deepseek-v4.1-flash-1017",
    ],
    "vision": [
        "google/gemini-2.5-flash-lite",
        "openai/gpt-4o-mini",
        "anthropic/claude-haiku-5.5",
    ],
    "audio": [
        "google/gemini-2.5-flash",
        "google/gemini-2.5-flash-lite",
    ],
    "embedding": [
        "openai/text-embedding-3-small",
        "openai/text-embedding-3-large",
        "qwen/qwen3-embedding-8b",
    ],
    "tools": [
        "anthropic/claude-haiku-5.5",
        "anthropic/claude-sonnet-5.5",
        "anthropic/claude-opus-5.5",
        "deepseek/deepseek-v4.1-flash-1017",
        "google/gemini-2.5-flash-lite",
    ],
}

_lock = threading.Lock()
_kept: dict[str, object] = {"at": 0.0, "models": None, "embeddings": None}


def models_for(needs: str) -> tuple[list[tuple[str, str]], bool]:
    """(id, name) of every model that can do this kind of job, common ones first, and whether the
    live list was reached (if not, only the common ones, with their ids as names)."""
    live = _live_models(needs)
    if live is None:
        return [(model, model) for model in COMMON[needs]], False
    names = dict(live)
    common = [(model, names[model]) for model in COMMON[needs] if model in names]
    rest = sorted((pair for pair in live if pair[0] not in COMMON[needs]), key=lambda pair: pair[0])
    return common + rest, True


def check_model(needs: str, model: str) -> str:
    """The model's id, trimmed, if OpenRouter offers it for this kind of job ("" is always fine: the
    default). With no live list to check against, any id is accepted."""
    model = model.strip()[:MODEL_ID_MAX_LENGTH]
    choices, live = models_for(needs)
    if model and live and model not in {choice_id for choice_id, _ in choices}:
        raise ModelNotOfferedError(f"OpenRouter has no {needs} model called {model}")
    return model


def _live_models(needs: str) -> list[tuple[str, str]] | None:
    chat, embeddings = _fetch_lists()
    if needs == "embedding":
        return embeddings
    if chat is None:
        return None
    return [(model["id"], model.get("name") or model["id"]) for model in chat if _can_do(model, needs)]


def _can_do(model: dict, needs: str) -> bool:
    architecture = model.get("architecture") or {}
    inputs = architecture.get("input_modalities") or []
    outputs = architecture.get("output_modalities") or ["text"]
    if "text" not in outputs:
        return False
    if needs == "vision":
        return "image" in inputs
    if needs == "audio":
        return "audio" in inputs
    if needs == "tools":
        return "tools" in (model.get("supported_parameters") or [])
    return True


def _fetch_lists() -> tuple[list[dict] | None, list[tuple[str, str]] | None]:
    """OpenRouter's chat models and its embedding models, each None if it couldn't be read."""
    with _lock:
        age = time.monotonic() - float(_kept["at"])
        if _kept["at"] and age < (KEEP_SECONDS if _kept["models"] is not None else RETRY_SECONDS):
            return _kept["models"], _kept["embeddings"]  # type: ignore[return-value]
        chat = _read("/models")
        embedding_list = _read("/embeddings/models")
        embeddings = (
            [(model["id"], model.get("name") or model["id"]) for model in embedding_list]
            if embedding_list is not None
            else None
        )
        _kept.update(at=time.monotonic(), models=chat, embeddings=embeddings)
        return chat, embeddings


def _read(path: str) -> list[dict] | None:
    if not is_configured():
        return None
    try:
        return get_from_openrouter(path)["data"]
    except Exception as error:
        log.warning("Couldn't read OpenRouter's list %s: %s", path, error)
        return None


def forget_kept_lists() -> None:
    """Fetch afresh next time (for tests)."""
    with _lock:
        _kept.update(at=0.0, models=None, embeddings=None)
