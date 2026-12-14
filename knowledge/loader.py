from __future__ import annotations

import re
from pathlib import Path

from knowledge.models import LegalChunk

ARTICLE_PATTERN = re.compile(
    r"^##\s+(第[一二三四五六七八九十百零〇\d]+条)\s*$\n(.*?)(?=^##\s+第[一二三四五六七八九十百零〇\d]+条\s*$|\Z)",
    re.MULTILINE | re.DOTALL,
)


def _read_markdown(path: Path) -> tuple[dict[str, str], str]:
    content = path.read_text(encoding="utf-8")
    if not content.startswith("---\n"):
        raise ValueError(f"{path.name} 缺少 YAML front matter")

    _, metadata_text, body = content.split("---", 2)
    metadata: dict[str, str] = {}
    for line in metadata_text.splitlines():
        if not line.strip():
            continue
        key, separator, value = line.partition(":")
        if not separator:
            raise ValueError(f"{path.name} 元数据格式错误：{line}")
        metadata[key.strip()] = value.strip()
    return metadata, body.strip()


def load_legal_chunks(directory: Path) -> list[LegalChunk]:
    """Load article-level chunks from the curated Markdown source files."""
    if not directory.exists():
        raise FileNotFoundError(f"知识库目录不存在：{directory}")

    chunks: list[LegalChunk] = []
    for path in sorted(directory.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        metadata, body = _read_markdown(path)
        required = ("source_id", "title", "document_type", "issuer", "source_url", "checked_on")
        missing = [key for key in required if not metadata.get(key)]
        if missing:
            raise ValueError(f"{path.name} 缺少元数据：{', '.join(missing)}")

        articles = list(ARTICLE_PATTERN.finditer(body))
        if not articles:
            raise ValueError(f"{path.name} 没有按条款标题切分的正文")
        for match in articles:
            text = match.group(2).strip()
            if not text:
                continue
            chunks.append(
                LegalChunk(
                    source_id=metadata["source_id"],
                    title=metadata["title"],
                    document_type=metadata["document_type"],
                    issuer=metadata["issuer"],
                    article=match.group(1),
                    source_url=metadata["source_url"],
                    checked_on=metadata["checked_on"],
                    text=text,
                )
            )
    return chunks
