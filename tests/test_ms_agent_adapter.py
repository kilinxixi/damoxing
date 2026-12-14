from __future__ import annotations

import os
from types import SimpleNamespace

from agents import ms_agent_adapter
from agents.ms_agent_adapter import _assistant_text, _normalize_api_key


def test_api_key_normalization_strips_outer_whitespace(monkeypatch) -> None:
    monkeypatch.setenv("DASHSCOPE_API_KEY", "  test-placeholder\t ")

    assert _normalize_api_key() == "test-placeholder"
    assert os.environ["DASHSCOPE_API_KEY"] == "test-placeholder"


def test_dotenv_key_overrides_stale_process_environment(
    monkeypatch, tmp_path
) -> None:
    (tmp_path / ".env").write_text(
        "DASHSCOPE_API_KEY=dotenv-placeholder\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(ms_agent_adapter, "PROJECT_ROOT", tmp_path)
    monkeypatch.setenv("DASHSCOPE_API_KEY", "stale-process-value")

    assert ms_agent_adapter._load_credentials() == "dotenv-placeholder"


def test_adapter_returns_only_the_final_assistant_message() -> None:
    messages = [
        SimpleNamespace(role="assistant", content="检索中"),
        SimpleNamespace(role="tool", content="条款"),
        SimpleNamespace(role="assistant", content="最终回答"),
    ]

    assert _assistant_text(messages) == "最终回答"
