"""
OpenRouter HTTP: sends requests to OpenRouter: a POST to a model, or a GET
of one of its public lists (the models it offers).

Shared by llm_client.py, embedding_client.py and the model settings' catalog
(features/model_settings/model_catalog.py), so the key, base URL and
certificate handling live in one place. Mirrors how macro-research calls
OpenRouter (an OpenAI-compatible API over plain HTTP).
"""

import ssl
from typing import Any

import httpx
import truststore

from app.config import settings

# Use the operating system's certificate store, so requests work behind
# networks that inspect TLS (the same fix macro-research uses).
_ssl_context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


def is_configured() -> bool:
    return bool(settings.openrouter_api_key)


def post_to_openrouter(path: str, payload: dict[str, Any]) -> dict[str, Any]:
    """POST a JSON payload to an OpenRouter endpoint (e.g. "/embeddings") and return the JSON reply."""
    with httpx.Client(verify=_ssl_context, timeout=60) as http:
        response = http.post(
            f"{settings.openrouter_base_url}{path}",
            headers={"Authorization": f"Bearer {settings.openrouter_api_key}"},
            json=payload,
        )
    response.raise_for_status()
    return response.json()


def get_from_openrouter(path: str) -> dict[str, Any]:
    """GET one of OpenRouter's public lists (e.g. "/models") and return the JSON reply. Needs no key."""
    with httpx.Client(verify=_ssl_context, timeout=30) as http:
        response = http.get(f"{settings.openrouter_base_url}{path}")
    response.raise_for_status()
    return response.json()
