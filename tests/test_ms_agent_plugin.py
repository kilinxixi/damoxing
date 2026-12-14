from __future__ import annotations

import asyncio
import json

from omegaconf import OmegaConf

from agents.plugins.labor_law import LaborLawTool


def test_modelscope_tool_exposes_and_runs_local_retrieval() -> None:
    config = OmegaConf.create(
        {"tools": {"labor_law": {"mcp": False, "include": ["search_labor_law"]}}}
    )
    tool = LaborLawTool(config)

    tools = asyncio.run(tool.get_tools())
    assert [item["tool_name"] for item in tools["labor_law"]] == ["search_labor_law"]

    result = asyncio.run(
        tool.call_tool(
            "labor_law",
            tool_name="search_labor_law",
            tool_args={"query": "试用期最长可以约定多久"},
        )
    )
    payload = json.loads(result)
    assert payload["results"]
    assert any("第十九条" in item["citation"] for item in payload["results"])
