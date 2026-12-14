from __future__ import annotations

from pathlib import Path

from eval.run_evaluation import (
    CaseResult,
    EvaluationCase,
    evaluate_cases,
    load_evaluation_cases,
    summarize_results,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_evaluation_set_is_valid_and_references_existing_articles() -> None:
    cases = load_evaluation_cases()

    assert len(cases) == 17
    assert len({case.case_id for case in cases}) == len(cases)
    assert sum(case.category == "out_of_scope" for case in cases) == 2
    results = evaluate_cases(cases, top_k=4)
    assert len(results) == len(cases)


def test_summary_calculates_recall_mrr_and_out_of_scope_accuracy() -> None:
    first = EvaluationCase(
        case_id="A",
        category="labor_contract",
        query="q1",
        expected=frozenset({("law", "第一条"), ("law", "第二条")}),
    )
    second = EvaluationCase(
        case_id="B",
        category="labor_contract",
        query="q2",
        expected=frozenset({("law", "第三条")}),
    )
    out_of_scope = EvaluationCase(
        case_id="C",
        category="out_of_scope",
        query="q3",
        expected=frozenset(),
    )
    results = [
        CaseResult(first, (("law", "第二条"),)),
        CaseResult(second, (("law", "第一条"), ("law", "第三条"))),
        CaseResult(out_of_scope, ()),
    ]

    summary = summarize_results(results, top_k=4)

    assert summary["recall_at_k"] == 0.75
    assert summary["hit_rate_at_k"] == 1.0
    assert summary["mrr_at_k"] == 0.75
    assert summary["out_of_scope_accuracy"] == 1.0
