"""
LLM client: sends a prompt to a chat model on OpenRouter (with a picture, for
a model that can see, or a sound, for one that can hear) and returns its text
reply; or one turn of a conversation with tools, returning the model's message
(its words, or the tools it wants called).

Knows nothing about entries or tags. The prompts themselves live with the
feature that uses them (e.g. features/tags/tag_suggester.py).
"""

import json
from typing import Any

from app.integrations.openrouter_http import post_to_openrouter


def ask_llm(system: str, user: str, model: str) -> str:
    """Send one system + user message and return the model's reply text."""
    reply = post_to_openrouter(
        "/chat/completions",
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.0,
            # Generous because some models think before answering.
            "max_tokens": 4096,
        },
    )
    return reply["choices"][0]["message"]["content"] or ""


def ask_llm_about_picture(system: str, user: str, picture_url: str, model: str) -> str:
    """Show a vision model one picture (a web address or a data: URL) with a prompt; return its reply text."""
    reply = post_to_openrouter(
        "/chat/completions",
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user},
                        {"type": "image_url", "image_url": {"url": picture_url}},
                    ],
                },
            ],
            "temperature": 0.0,
            "max_tokens": 1024,
        },
    )
    return reply["choices"][0]["message"]["content"] or ""


def ask_llm_about_audio(system: str, user: str, audio_base64: str, audio_format: str, model: str) -> str:
    """Let a model that can hear take one recording (base64, e.g. format "m4a") with a prompt; return its reply."""
    reply = post_to_openrouter(
        "/chat/completions",
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user},
                        {"type": "input_audio", "input_audio": {"data": audio_base64, "format": audio_format}},
                    ],
                },
            ],
            "temperature": 0.0,
            "max_tokens": 4096,
        },
    )
    return reply["choices"][0]["message"]["content"] or ""


def ask_llm_with_tools(messages: list[dict[str, Any]], tools: list[dict[str, Any]], model: str) -> dict[str, Any]:
    """One turn of a conversation that may call tools (OpenAI's format: each tool is
    {"type": "function", "function": {name, description, parameters}}). Returns the model's
    message: its "content", and its "tool_calls" when it wants tools run before it answers."""
    reply = post_to_openrouter(
        "/chat/completions",
        {"model": model, "messages": messages, "tools": tools, "temperature": 0.3, "max_tokens": 4096},
    )
    return reply["choices"][0]["message"]


def extract_json(text: str) -> Any:
    """Pull the JSON value out of a reply that may be wrapped in ``` fences or extra words."""
    starts = [i for i in (text.find("{"), text.find("[")) if i != -1]
    if not starts:
        raise ValueError(f"No JSON found in model reply: {text[:200]}")
    end = max(text.rfind("}"), text.rfind("]"))
    return json.loads(text[min(starts) : end + 1])
