from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any

from dataeval.core.models import DatasetManifest, EvaluationReport, OperatorResult
from dataeval.core.profiler import profile_dataset, summarize_profile
from dataeval.core.scoring import risk_level, weighted_average
from dataeval.operators.registry import default_operators, selected_operators
from dataeval.spec.quality_spec import DIMENSION_ORDER, DIMENSIONS, INDICATORS


def evaluate_manifest(manifest: DatasetManifest, base_dir, operator_ids: list[str] | None = None) -> EvaluationReport:
    profile = profile_dataset(manifest, base_dir)
    operators = selected_operators(operator_ids) if operator_ids is not None else default_operators()
    results = [operator.evaluate(manifest, profile) for operator in operators]
    dimensions = _build_dimension_tree(results)
    final_score = weighted_average([(item["score"], 1.0) for item in dimensions.values()])

    summary = {
        "总评分": final_score,
        "风险等级": risk_level(final_score),
        "高质量候选": all(item["score"] >= 90 for item in dimensions.values()),
        "样本数": profile["sample_count"],
        "已运行算子数": len(results),
        "已选择算子数": len(operators),
        "指标总数": len(INDICATORS),
        "已覆盖指标数": len({result.metric_id for result in results}),
    }

    return EvaluationReport(
        dataset={
            "数据集ID": manifest.dataset_id,
            "名称": manifest.name,
            "类型": manifest.dataset_type,
            "领域": manifest.domain,
        },
        summary=summary,
        dimensions=dimensions,
        indicators=[indicator for dimension in dimensions.values() for indicator in dimension["indicators"]],
        operator_results=[asdict(result) for result in results],
        profile_summary=summarize_profile(profile),
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


def report_to_dict(report: EvaluationReport) -> dict[str, Any]:
    return asdict(report)


def _build_dimension_tree(results: list[OperatorResult]) -> dict[str, Any]:
    by_indicator: dict[str, list[OperatorResult]] = {}
    for result in results:
        by_indicator.setdefault(result.metric_id, []).append(result)

    dimensions: dict[str, Any] = {}
    for dimension_id in DIMENSION_ORDER:
        dimension_spec = DIMENSIONS[dimension_id]
        indicator_items = []
        for indicator_id in dimension_spec.indicator_ids:
            indicator_spec = INDICATORS[indicator_id]
            operator_results = by_indicator.get(indicator_id, [])
            if operator_results:
                score = weighted_average([(item.score, 1.0) for item in operator_results])
                status = "已评估"
                indicator_risk = risk_level(score)
            else:
                score = 0.0
                status = "待实现"
                indicator_risk = "待实现"
            indicator_items.append(
                {
                    "id": indicator_spec.id,
                    "code": indicator_spec.code,
                    "name": indicator_spec.name,
                    "definition": indicator_spec.definition,
                    "dimension_id": dimension_id,
                    "dimension_name": dimension_spec.name,
                    "score": score,
                    "risk_level": indicator_risk,
                    "status": status,
                    "operators": [_operator_item(item) for item in operator_results],
                    "operator_count": len(operator_results),
                    "issue_count": sum(len(item.sample_issues) for item in operator_results),
                    "recommendations": [
                        recommendation
                        for item in operator_results
                        for recommendation in item.recommendations
                    ],
                }
            )
        scored = [item for item in indicator_items if item["status"] == "已评估"]
        score = weighted_average([(item["score"], 1.0) for item in scored]) if scored else 0.0
        dimensions[dimension_id] = {
            "id": dimension_spec.id,
            "name": dimension_spec.name,
            "description": dimension_spec.description,
            "score": score,
            "risk_level": risk_level(score),
            "indicator_count": len(indicator_items),
            "covered_indicator_count": len(scored),
            "indicators": indicator_items,
        }
    return dimensions


def _operator_item(result: OperatorResult) -> dict[str, Any]:
    return {
        "operator_id": result.operator_id,
        "operator_name": result.operator_name,
        "score": result.score,
        "risk_level": result.risk_level,
        "status": result.status,
        "evidence": result.evidence,
        "raw_values": result.raw_values,
        "sample_issues": result.sample_issues,
        "recommendations": result.recommendations,
        "confidence": result.confidence,
    }
