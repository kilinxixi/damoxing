from __future__ import annotations

from pathlib import Path

import pytest

from knowledge.loader import load_legal_chunks
from knowledge.retriever import search_legal_chunks

PROJECT_ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = PROJECT_ROOT / "data" / "knowledge"


def test_loader_creates_one_chunk_per_article() -> None:
    chunks = load_legal_chunks(KNOWLEDGE_DIR)

    assert len(chunks) == 165
    assert {chunk.source_id for chunk in chunks} == {
        "annual_leave_regulation",
        "enterprise_annual_leave_measures",
        "labor_contract_law",
        "labor_contract_implementation_regulation",
    }
    counts = {
        source_id: sum(chunk.source_id == source_id for chunk in chunks)
        for source_id in {chunk.source_id for chunk in chunks}
    }
    assert counts == {
        "annual_leave_regulation": 10,
        "enterprise_annual_leave_measures": 19,
        "labor_contract_law": 98,
        "labor_contract_implementation_regulation": 38,
    }


def test_search_finds_unpaid_leave_compensation_rules() -> None:
    results = search_legal_chunks("未休年休假工资如何计算", knowledge_dir=KNOWLEDGE_DIR)

    assert results
    assert any("第十条" in result["citation"] for result in results)
    assert all(result["source_url"].startswith("https://www.gov.cn/") for result in results)


def test_search_expands_common_year_leave_synonym() -> None:
    results = search_legal_chunks("年假天数", knowledge_dir=KNOWLEDGE_DIR)

    assert results
    assert any("第三条" in result["citation"] for result in results)


def test_search_finds_new_employee_proration_article() -> None:
    results = search_legal_chunks("新入职当年年休假怎么折算", knowledge_dir=KNOWLEDGE_DIR)

    assert results
    assert any("第五条" in result["citation"] for result in results)


def test_search_finds_written_contract_deadline() -> None:
    results = search_legal_chunks("建立劳动关系多久内必须签书面合同", knowledge_dir=KNOWLEDGE_DIR)

    assert results
    assert any("第十条" in result["citation"] for result in results)
    assert any("中华人民共和国劳动合同法" in result["title"] for result in results)


def test_search_finds_probation_duration_without_annual_leave_expansion() -> None:
    results = search_legal_chunks("试用期最长几个月", knowledge_dir=KNOWLEDGE_DIR)

    assert results
    assert any("第十九条" in result["citation"] for result in results)
    assert all("年休假" not in result["title"] for result in results)


def test_search_finds_written_contract_change_rule() -> None:
    results = search_legal_chunks("劳动合同变更需要书面协商一致吗", knowledge_dir=KNOWLEDGE_DIR)

    assert results
    assert any("第三十五条" in result["citation"] for result in results)


def test_search_returns_no_results_for_unrelated_question() -> None:
    results = search_legal_chunks("今天的天气怎么样", knowledge_dir=KNOWLEDGE_DIR)

    assert results == []


def test_search_validates_empty_query_and_top_k() -> None:
    with pytest.raises(ValueError, match="问题不能为空"):
        search_legal_chunks("   ", knowledge_dir=KNOWLEDGE_DIR)

    with pytest.raises(ValueError, match="top_k"):
        search_legal_chunks("年休假", top_k=0, knowledge_dir=KNOWLEDGE_DIR)
