from __future__ import annotations

from typing import Any

from dataeval.core.models import OperatorResult
from dataeval.spec.quality_spec import DIMENSIONS, get_indicator


def build_result(
    *,
    operator_id: str,
    operator_name: str,
    metric_id: str,
    status: str,
    raw_values: dict[str, Any],
    score: float,
    risk_level: str,
    evidence: list[str],
    sample_issues: list[dict[str, Any]],
    confidence: float,
    recommendations: list[str],
) -> OperatorResult:
    indicator = get_indicator(metric_id)
    dimension = DIMENSIONS[indicator.dimension_id]
    return OperatorResult(
        operator_id=operator_id,
        operator_name=operator_name,
        metric_id=metric_id,
        metric_name=indicator.name,
        dimension_id=dimension.id,
        dimension_name=dimension.name,
        status=status,
        raw_values=raw_values,
        score=score,
        risk_level=risk_level,
        evidence=evidence,
        sample_issues=sample_issues,
        confidence=confidence,
        recommendations=recommendations,
    )
