from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from knowledge.loader import load_legal_chunks
from knowledge.models import LegalChunk
from knowledge.retriever import DEFAULT_KNOWLEDGE_DIR, search_legal_chunks

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = Path(__file__).with_name("evaluation_set.json")
ARTICLE_KEY = tuple[str, str]


@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    category: str
    query: str
    expected: frozenset[ARTICLE_KEY]


@dataclass(frozen=True)
class CaseResult:
    case: EvaluationCase
    retrieved: tuple[ARTICLE_KEY, ...]


def _article_key(source_id: Any, article: Any, case_id: str) -> ARTICLE_KEY:
    if not isinstance(source_id, str) or not source_id:
        raise ValueError(f"{case_id}: expected source_id must be a non-empty string")
    if not isinstance(article, str) or not article:
        raise ValueError(f"{case_id}: expected article must be a non-empty string")
    return source_id, article


def load_evaluation_cases(path: Path = DEFAULT_DATASET) -> list[EvaluationCase]:
    """Load and validate the curated JSON retrieval evaluation set."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to read evaluation set {path}: {exc}") from exc

    raw_cases = payload.get("cases") if isinstance(payload, dict) else None
    if not isinstance(raw_cases, list) or not raw_cases:
        raise ValueError("Evaluation set must contain a non-empty 'cases' list")

    cases: list[EvaluationCase] = []
    seen_ids: set[str] = set()
    for raw_case in raw_cases:
        if not isinstance(raw_case, dict):
            raise ValueError("Each evaluation case must be an object")

        case_id = raw_case.get("id")
        category = raw_case.get("category")
        query = raw_case.get("query")
        expected_raw = raw_case.get("expected")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("Each evaluation case must have a non-empty id")
        if case_id in seen_ids:
            raise ValueError(f"Duplicate evaluation case id: {case_id}")
        if not isinstance(category, str) or not category.strip():
            raise ValueError(f"{case_id}: category must be a non-empty string")
        if not isinstance(query, str) or not query.strip():
            raise ValueError(f"{case_id}: query must be a non-empty string")
        if not isinstance(expected_raw, list):
            raise ValueError(f"{case_id}: expected must be a list")

        expected = frozenset(
            _article_key(item.get("source_id"), item.get("article"), case_id)
            for item in expected_raw
            if isinstance(item, dict)
        )
        if len(expected) != len(expected_raw):
            raise ValueError(f"{case_id}: each expected article must be an object")
        if category == "out_of_scope" and expected:
            raise ValueError(f"{case_id}: out_of_scope cases cannot have expected articles")
        if category != "out_of_scope" and not expected:
            raise ValueError(f"{case_id}: in-scope cases need expected articles")

        seen_ids.add(case_id)
        cases.append(
            EvaluationCase(
                case_id=case_id,
                category=category,
                query=query.strip(),
                expected=expected,
            )
        )
    return cases


def evaluate_cases(
    cases: list[EvaluationCase],
    top_k: int = 4,
    knowledge_dir: Path = DEFAULT_KNOWLEDGE_DIR,
) -> list[CaseResult]:
    """Run local retrieval for every case and retain its ranked article labels."""
    if top_k < 1:
        raise ValueError("top_k 必须大于 0")

    chunks = load_legal_chunks(knowledge_dir)
    key_by_citation = {
        chunk.citation: (chunk.source_id, chunk.article)
        for chunk in chunks
    }
    known_articles = set(key_by_citation.values())
    for case in cases:
        unknown = case.expected - known_articles
        if unknown:
            raise ValueError(f"{case.case_id}: expected article not found: {sorted(unknown)}")

    results: list[CaseResult] = []
    for case in cases:
        retrieved = search_legal_chunks(case.query, chunks=chunks, top_k=top_k)
        ranked_articles = tuple(
            key_by_citation[item["citation"]]
            for item in retrieved
        )
        results.append(CaseResult(case=case, retrieved=ranked_articles))
    return results


def summarize_results(results: list[CaseResult], top_k: int = 4) -> dict[str, float | int | None]:
    """Calculate retrieval ranking and out-of-scope rejection metrics."""
    in_scope = [result for result in results if result.case.expected]
    out_of_scope = [result for result in results if not result.case.expected]

    recalls: list[float] = []
    reciprocal_ranks: list[float] = []
    hits = 0
    for result in in_scope:
        retrieved = result.retrieved[:top_k]
        relevant = result.case.expected.intersection(retrieved)
        recalls.append(len(relevant) / len(result.case.expected))
        if relevant:
            hits += 1
            first_rank = next(
                rank
                for rank, article in enumerate(retrieved, start=1)
                if article in result.case.expected
            )
            reciprocal_ranks.append(1 / first_rank)
        else:
            reciprocal_ranks.append(0.0)

    correctly_rejected = sum(not result.retrieved for result in out_of_scope)
    return {
        "total_cases": len(results),
        "in_scope_cases": len(in_scope),
        "out_of_scope_cases": len(out_of_scope),
        "recall_at_k": sum(recalls) / len(recalls) if recalls else None,
        "hit_rate_at_k": hits / len(in_scope) if in_scope else None,
        "mrr_at_k": (
            sum(reciprocal_ranks) / len(reciprocal_ranks)
            if reciprocal_ranks
            else None
        ),
        "out_of_scope_accuracy": (
            correctly_rejected / len(out_of_scope)
            if out_of_scope
            else None
        ),
    }


def _format_citation(key: ARTICLE_KEY, chunks_by_key: dict[ARTICLE_KEY, LegalChunk]) -> str:
    chunk = chunks_by_key[key]
    return chunk.citation


def print_report(results: list[CaseResult], top_k: int) -> None:
    chunks = load_legal_chunks(DEFAULT_KNOWLEDGE_DIR)
    chunks_by_key = {(chunk.source_id, chunk.article): chunk for chunk in chunks}

    for result in results:
        case = result.case
        if case.expected:
            rank = next(
                (
                    index
                    for index, key in enumerate(result.retrieved[:top_k], start=1)
                    if key in case.expected
                ),
                None,
            )
            status = f"命中@{rank}" if rank else f"未命中@{top_k}"
            expected = "、".join(
                _format_citation(key, chunks_by_key)
                for key in sorted(case.expected)
            )
        else:
            status = "范围外拒答正确" if not result.retrieved else "范围外误召回"
            expected = "无"
        retrieved = "、".join(
            _format_citation(key, chunks_by_key)
            for key in result.retrieved[:top_k]
        ) or "无结果"
        print(f"[{status}] {case.case_id} {case.query}")
        print(f"  目标：{expected}")
        print(f"  召回：{retrieved}")

    summary = summarize_results(results, top_k)

    def percentage(value: float | None) -> str:
        return "N/A" if value is None else f"{value:.1%}"

    print(f"\n评测汇总（Top-{top_k}，本地检索，不调用模型）")
    print(f"样本数：{summary['total_cases']}")
    print(
        "范围内问题："
        f"{summary['in_scope_cases']}；"
        f"Recall@{top_k}：{percentage(summary['recall_at_k'])}；"
        f"HitRate@{top_k}：{percentage(summary['hit_rate_at_k'])}；"
        f"MRR@{top_k}：{percentage(summary['mrr_at_k'])}"
    )
    print(
        f"范围外问题：{summary['out_of_scope_cases']}；"
        f"无结果准确率：{percentage(summary['out_of_scope_accuracy'])}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="评测本地劳动法规条款检索")
    parser.add_argument("--top-k", type=int, default=4, help="检索结果条数（1 到 8，默认 4）")
    args = parser.parse_args()

    cases = load_evaluation_cases()
    results = evaluate_cases(cases, top_k=args.top_k)
    print_report(results, top_k=args.top_k)


if __name__ == "__main__":
    main()
