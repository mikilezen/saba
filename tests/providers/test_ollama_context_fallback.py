from __future__ import annotations

import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from saba.providers.base import ProviderCallContext
from saba.providers.openai_compat_provider import OpenAICompatProvider
from saba.providers.registry import find_by_name


def _ollama_context_error() -> Exception:
    class FakeBadRequestError(Exception):
        pass

    err = FakeBadRequestError("Bad request")
    err.status_code = 400
    err.body = {
        "message": (
            "the prompt is longer than the context length currently available to the model; "
            "shorten the prompt, adjust the context length in settings, or use a model with a "
            "longer context length"
        )
    }
    return err


@pytest.mark.asyncio
async def test_ollama_chat_falls_back_to_native_api_with_num_ctx() -> None:
    spec = find_by_name("ollama")
    assert spec is not None
    provider = OpenAICompatProvider(
        api_key=None,
        api_base="http://localhost:11434/v1",
        default_model="llama3.2",
        spec=spec,
        provider_name="ollama",
    )

    fake_client = MagicMock()
    fake_client.chat.completions.create = AsyncMock(side_effect=_ollama_context_error())
    provider._ensure_client = AsyncMock(return_value=fake_client)

    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "model": "llama3.2",
                "message": {"role": "assistant", "content": "Hello from Ollama!"},
                "done": True,
                "prompt_eval_count": 5100,
                "eval_count": 12,
            },
        )

    transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient

    def mock_async_client(**kwargs: Any) -> httpx.AsyncClient:
        kwargs["transport"] = transport
        return real_async_client(**kwargs)

    with patch("saba.providers.openai_compat_provider.httpx.AsyncClient", side_effect=mock_async_client):
        response = await provider.chat(
            messages=[
                {"role": "system", "content": "sys"},
                {"role": "user", "content": "hi"},
            ],
            model="llama3.2",
            max_tokens=2048,
            provider_context=ProviderCallContext(context_window_tokens=32768),
        )

    assert captured["url"] == "http://localhost:11434/api/chat"
    assert captured["body"]["options"]["num_ctx"] >= 16384
    assert captured["body"]["options"]["num_ctx"] <= 32768
    assert captured["body"]["stream"] is False
    assert response.finish_reason == "stop"
    assert response.content == "Hello from Ollama!"
    assert response.usage is not None
    assert response.usage.input_tokens == 5100
    assert response.usage.output_tokens == 12


@pytest.mark.asyncio
async def test_ollama_chat_stream_falls_back_to_native_api_with_num_ctx() -> None:
    spec = find_by_name("ollama")
    assert spec is not None
    provider = OpenAICompatProvider(
        api_key=None,
        api_base="http://localhost:11434/v1",
        default_model="llama3.2",
        spec=spec,
        provider_name="ollama",
    )

    fake_client = MagicMock()
    fake_client.chat.completions.create = AsyncMock(side_effect=_ollama_context_error())
    provider._ensure_client = AsyncMock(return_value=fake_client)

    ndjson = "\n".join([
        json.dumps({"message": {"role": "assistant", "content": "Hel"}, "done": False}),
        json.dumps({
            "message": {
                "role": "assistant",
                "content": "lo!",
                "tool_calls": [{"function": {"name": "read_file", "arguments": {"path": "a.txt"}}}],
            },
            "done": True,
            "prompt_eval_count": 4800,
            "eval_count": 9,
        }),
    ]).encode("utf-8")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=ndjson)

    transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient

    def mock_async_client(**kwargs: Any) -> httpx.AsyncClient:
        kwargs["transport"] = transport
        return real_async_client(**kwargs)

    deltas: list[str] = []
    tool_deltas: list[dict[str, Any]] = []

    async def on_content(delta: str) -> None:
        deltas.append(delta)

    async def on_tool(delta: dict[str, Any]) -> None:
        tool_deltas.append(delta)

    with patch("saba.providers.openai_compat_provider.httpx.AsyncClient", side_effect=mock_async_client):
        response = await provider.chat_stream(
            messages=[
                {"role": "assistant", "content": None, "tool_calls": [
                    {"id": "tc1", "type": "function", "function": {"name": "list_dir", "arguments": "{}"}},
                ]},
                {"role": "tool", "tool_call_id": "tc1", "content": "ok"},
                {"role": "user", "content": "hi"},
            ],
            model="llama3.2",
            on_content_delta=on_content,
            on_tool_call_delta=on_tool,
        )

    assert deltas == ["Hel", "lo!"]
    assert len(tool_deltas) == 1
    assert tool_deltas[0]["name"] == "read_file"
    assert response.finish_reason == "tool_calls"
    assert response.content == "Hello!"
    assert len(response.tool_calls) == 1
    assert response.tool_calls[0].name == "read_file"
    assert response.tool_calls[0].arguments == {"path": "a.txt"}
