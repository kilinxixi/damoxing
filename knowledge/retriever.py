from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

from knowledge.loader import load_legal_chunks
from knowledge.models import LegalChunk

DEFAULT_KNOWLEDGE_DIR = Path(__file__).resolve().parents[1] / "data" / "knowledge"
STOP_CHARACTERS = set("的了和是在与为及其本个等则由把被而于将还已可应不有而且")


def _terms(text: str) -> list[str]:
    terms: list[str] = []
    for part in re.findall(r"[a-zA-Z0-9]+|[\u4e00-\u9fff]+", text.lower()):
        if re.fullmatch(r"[a-zA-Z0-9]+", part):
            terms.append(part)
            continue
        terms.extend(
            f"b:{part[index:index + 2]}"
            for index in range(len(part) - 1)
            if part[index] not in STOP_CHARACTERS
            and part[index + 1] not in STOP_CHARACTERS
        )
    return terms


def search_legal_chunks(
    query: str,
    chunks: list[LegalChunk] | None = None,
    top_k: int = 4,
    knowledge_dir: Path = DEFAULT_KNOWLEDGE_DIR,
) -> list[dict[str, Any]]:
    """Rank article chunks with a lightweight BM25-style lexical retriever."""
    normalized_query = query.strip().replace("年假", "年休假")
    if not normalized_query:
        raise ValueError("问题不能为空")
    if not 1 <= top_k <= 8:
        raise ValueError("top_k 必须在 1 到 8 之间")
    if any(term in normalized_query for term in ("年休假", "年假")) and any(
        term in normalized_query for term in ("天数", "几天", "多少天")
    ):
        normalized_query += " 累计工作 5天 10天 15天"

    corpus = chunks if chunks is not None else load_legal_chunks(knowledge_dir)
    if not corpus:
        raise ValueError("知识库中没有可检索的法规条款")

    query_terms = set(_terms(normalized_query))
    if not query_terms:
        return []

    tokenized = [_terms(f"{item.article} {item.text}") for item in corpus]
    document_frequencies: Counter[str] = Counter()
    for tokens in tokenized:
        document_frequencies.update(set(tokens))

    count = len(corpus)
    average_length = sum(len(tokens) for tokens in tokenized) / count
    scored: list[tuple[float, LegalChunk]] = []
    for chunk, tokens in zip(corpus, tokenized):
        frequencies = Counter(tokens)
        score = 0.0
        for term in query_terms:
            frequency = frequencies[term]
            if not frequency:
                continue
            document_frequency = document_frequencies[term]
            inverse_frequency = math.log(
                1 + (count - document_frequency + 0.5) / (document_frequency + 0.5)
            )
            length_norm = 1.2 * (1 - 0.75 + 0.75 * len(tokens) / average_length)
            score += (
                inverse_frequency
                * frequency
                * 2.2
                / (frequency + length_norm)
            )

        compact_query = re.sub(r"\s+", "", normalized_query)
        compact_text = re.sub(r"\s+", "", chunk.text)
        if len(compact_query) >= 2 and compact_query in compact_text:
            score += 1.0
        if score > 0:
            scored.append((score, chunk))

    scored.sort(key=lambda result: result[0], reverse=True)
    return [
        {
            "citation": chunk.citation,
            "title": chunk.title,
            "document_type": chunk.document_type,
            "issuer": chunk.issuer,
            "article": chunk.article,
            "text": chunk.text,
            "source_url": chunk.source_url,
            "checked_on": chunk.checked_on,
            "score": round(score, 4),
        }
        for score, chunk in scored[:top_k]
    ]


def search_labor_law(args: dict[str, Any]) -> dict[str, Any]:
    query = args.get("query")
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query 必须是非空字符串")
    top_k = args.get("top_k", 4)
    if isinstance(top_k, bool) or not isinstance(top_k, int):
        raise ValueError("top_k 必须是整数")
    return {
        "query": query,
        "results": search_legal_chunks(query=query, top_k=top_k),
    }
