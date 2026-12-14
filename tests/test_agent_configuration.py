from __future__ import annotations

from pathlib import Path

from ms_agent.config.config import Config
from ms_agent.llm.dashscope_llm import DashScope
from ms_agent.tools.tool_manager import ToolManager

PROJECT_ROOT = Path(__file__).resolve().parents[1]
AGENT_CONFIG = PROJECT_ROOT / "agents" / "agent.yaml"


def test_ms_agent_loads_the_local_retrieval_plugin(monkeypatch) -> None:
    monkeypatch.setenv("DASHSCOPE_API_KEY", "test-placeholder")
    config = Config.from_task(str(AGENT_CONFIG))
    manager = ToolManager(config, trust_remote_code=True)

    assert any(type(tool).__name__ == "LaborLawTool" for tool in manager.extra_tools)


def test_dashscope_legacy_provider_config_loads_without_network(monkeypatch) -> None:
    monkeypatch.setenv("DASHSCOPE_API_KEY", "test-placeholder")
    config = Config.from_task(str(AGENT_CONFIG))

    assert config.llm.dashscope_api_key == "test-placeholder"
    assert (
        config.llm.dashscope_base_url
        == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    DashScope(config)
