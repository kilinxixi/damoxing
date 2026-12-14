from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = Path(__file__).resolve().with_name("agent.yaml")


def _normalize_api_key() -> str:
    api_key = os.getenv("DASHSCOPE_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "尚未配置 DASHSCOPE_API_KEY。请在本地复制 .env.example 为 .env 后填写；"
            "不要把密钥发到聊天或提交到仓库。"
        )
    os.environ["DASHSCOPE_API_KEY"] = api_key
    return api_key


def _load_credentials() -> str:
    load_dotenv(PROJECT_ROOT / ".env", override=True)
    return _normalize_api_key()


def _assistant_text(messages: Any) -> str:
    if not isinstance(messages, list):
        raise RuntimeError("ModelScope-Agent 返回了无法识别的消息格式")
    answers = [
        str(message.content)
        for message in messages
        if getattr(message, "role", None) == "assistant"
        and getattr(message, "content", None)
    ]
    if not answers:
        raise RuntimeError("ModelScope-Agent 未返回可展示的回答")
    return answers[-1]


async def _run_agent(question: str) -> str:
    from ms_agent.agent import LLMAgent
    from ms_agent.config.config import Config

    config = Config.from_task(str(CONFIG_PATH))
    config.llm.model = os.getenv("MODEL_NAME", "qwen-plus")
    agent = LLMAgent(config=config, trust_remote_code=True)
    try:
        messages = await agent.run(question)
        return _assistant_text(messages)
    finally:
        await agent.cleanup_tools()


def ask_agent(question: str) -> str:
    """Run one non-streaming ModelScope-Agent request."""
    _load_credentials()
    try:
        return asyncio.run(_run_agent(question))
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(f"ModelScope-Agent 调用失败：{exc}") from exc
