from __future__ import annotations

import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from saba.config.schema import Config, ModelPresetConfig
from saba.providers.factory import make_provider
from saba.providers.openai_compat_provider import OpenAICompatProvider
from saba.providers.registry import find_by_name
from saba.webui.settings_models import (
    _provider_settings_row,
    update_provider_settings,
)


def test_ollama_settings_row_exposes_gpu_availability_and_updates(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "saba.webui.settings_models._detect_gpu_availability",
        lambda: (True, "NVIDIA GeForce RTX 4060"),
    )
    config = Config()
    spec = find_by_name("ollama")
    assert spec is not None

    row = _provider_settings_row(
        "ollama",
        spec,
        config.providers.ollama,
        lambda _spec: None,
    )
    assert "use_gpu" in row["advanced_fields"]
    assert row["use_gpu"] is True
    assert row["gpu_available"] is True
    assert row["gpu_name"] == "NVIDIA GeForce RTX 4060"

    update_provider_settings(config, {"provider": ["ollama"], "use_gpu": ["false"]})
    assert config.providers.ollama.use_gpu is False

    provider = make_provider(config, preset=ModelPresetConfig(model="ollama/llama3.2", provider="ollama"))
    assert isinstance(provider, OpenAICompatProvider)
    assert provider._ollama_use_gpu is False


@pytest.mark.asyncio
async def test_ollama_cpu_only_mode_uses_native_api_with_num_gpu_zero() -> None:
    spec = find_by_name("ollama")
    assert spec is not None
    provider = OpenAICompatProvider(
        api_key=None,
        api_base="http://localhost:11434/v1",
        default_model="llama3.2",
        spec=spec,
        ollama_use_gpu=False,
        provider_name="ollama",
    )

    fake_client = MagicMock()
    fake_client.chat.completions.create = AsyncMock(
        side_effect=AssertionError("OpenAI /v1 endpoint should not be called when use_gpu=False")
    )
    provider._ensure_client = AsyncMock(return_value=fake_client)

    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "model": "llama3.2",
                "message": {"role": "assistant", "content": "CPU reply"},
                "done": True,
            },
        )

    transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient

    def mock_async_client(**kwargs: Any) -> httpx.AsyncClient:
        kwargs["transport"] = transport
        return real_async_client(**kwargs)

    with patch("saba.providers.openai_compat_provider.httpx.AsyncClient", side_effect=mock_async_client):
        response = await provider.chat(
            messages=[{"role": "user", "content": "hi"}],
            model="llama3.2",
        )

    assert captured["url"] == "http://localhost:11434/api/chat"
    assert captured["body"]["options"]["num_gpu"] == 0
    assert response.finish_reason == "stop"
    assert response.content == "CPU reply"
