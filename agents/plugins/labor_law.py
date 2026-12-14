from __future__ import annotations

import json
from typing import Any

from ms_agent.llm.utils import Tool
from ms_agent.tools.base import ToolBase

from knowledge.retriever import search_labor_law


class LaborLawTool(ToolBase):
    SERVER_NAME = "labor_law"

    def __init__(self, config: Any) -> None:
        super().__init__(config)
        tool_config = getattr(config.tools, self.SERVER_NAME, None)
        self.exclude_func(tool_config)

    async def connect(self) -> None:
        return None

    async def _get_tools_inner(self) -> dict[str, list[Tool]]:
        return {
            self.SERVER_NAME: [
                Tool(
                    tool_name="search_labor_law",
                    server_name=self.SERVER_NAME,
                    description=(
                        "检索全国劳动法规原文条款。回答劳动合同订立、试用期、变更、"
                        "解除、终止及带薪年休假问题前必须调用。"
                    ),
                    parameters={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "用户关于全国劳动法规的问题",
                            },
                            "top_k": {
                                "type": "integer",
                                "description": "返回条款数量，1 到 8，默认 4",
                            },
                        },
                        "required": ["query"],
                    },
                )
            ]
        }

    async def call_tool(
        self,
        server_name: str,
        *,
        tool_name: str,
        tool_args: dict[str, Any],
    ) -> str:
        if server_name != self.SERVER_NAME or tool_name != "search_labor_law":
            raise ValueError(f"不支持的工具调用：{server_name}/{tool_name}")
        return json.dumps(search_labor_law(tool_args), ensure_ascii=False)
