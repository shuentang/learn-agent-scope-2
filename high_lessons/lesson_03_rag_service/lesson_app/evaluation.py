"""真实检索评估：固定 20 条查询，输出可复查记录。"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .knowledge import load_sae_chunks
from .service import search_excel


@dataclass(frozen=True)
class EvaluationCase:
    question: str
    expected_code: str | None


def build_cases(excel_path) -> list[EvaluationCase]:
    chunks = load_sae_chunks(excel_path)
    cases = [
        EvaluationCase(
            question=f"{chunk.metadata['code']} 的含义是什么？",
            expected_code=chunk.metadata["code"],
        )
        for chunk in chunks[:18]
    ]
    cases.extend(
        [
            EvaluationCase("本课程没有的虚构故障码 PFFFF 是什么？", None),
            EvaluationCase("不存在的火星发动机量子故障如何维修？", None),
        ],
    )
    return cases


async def evaluate(settings, top_k: int = 3) -> dict:
    cases = build_cases(settings.excel_path)
    records = []
    matched = 0
    expected_hits = 0
    for case in cases:
        result = await search_excel(settings, case.question, top_k=top_k)
        actual = [citation.code for citation in result.citations]
        success = (not actual) if case.expected_code is None else case.expected_code in actual
        if case.expected_code is not None:
            expected_hits += 1
            matched += int(success)
        records.append({
            **asdict(case), "actual_codes": actual, "status": result.status,
            "passed": success,
        })
    return {
        "total": len(cases),
        "evaluated_expected_hits": expected_hits,
        "recall_at_k": matched / expected_hits if expected_hits else 0,
        "passed": sum(record["passed"] for record in records),
        "records": records,
    }
