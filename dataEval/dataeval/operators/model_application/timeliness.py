from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import clamp_score, rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.helpers import build_result


class TimelinessOperator(QualityOperator):
    operator_id = "MA-015-OP-001"
    operator_name = "最新数据时间窗口检查算子"
    metric_id = "MA-015"
    metric_name = "内容时效性"
    dimension = "model_application"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        timestamp_max = profile.get("timestamp_max")
        max_age_days = manifest.expectations.get("max_age_days")
        if not timestamp_max or not max_age_days:
            score = 60.0
            evidence = ["未完整配置时间字段或最大允许数据年龄。"]
            issues = [{"问题": "缺少时效性配置"}]
            confidence = 0.5
        else:
            latest = datetime.fromisoformat(timestamp_max)
            age_days = (datetime.now(timezone.utc).replace(tzinfo=None) - latest).days
            score = rate_to_score(max(0.0, 1.0 - age_days / max_age_days))
            evidence = [f"最新样本时间为 {timestamp_max}；距今 {age_days} 天。"]
            issues = [] if age_days <= max_age_days else [{"最大允许天数": max_age_days, "实际距今天数": age_days}]
            confidence = 0.85
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"最早时间": profile.get("timestamp_min"), "最新时间": timestamp_max, "最大允许天数": max_age_days},
            score=clamp_score(score),
            risk_level=risk_level(score),
            evidence=evidence,
            sample_issues=issues,
            confidence=confidence,
            recommendations=["更新过期数据，或补充时间字段元数据。"] if issues else [],
        )


class TemporalCoverageOperator(QualityOperator):
    operator_id = "MA-015-OP-002"
    operator_name = "时间覆盖跨度检查算子"
    metric_id = "MA-015"
    metric_name = "内容时效性"
    dimension = "model_application"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        timestamp_min = profile.get("timestamp_min")
        timestamp_max = profile.get("timestamp_max")
        required_days = manifest.expectations.get("minimum_time_span_days")
        if timestamp_min and timestamp_max:
            start = datetime.fromisoformat(timestamp_min)
            end = datetime.fromisoformat(timestamp_max)
            span_days = max((end - start).days, 0)
        else:
            span_days = 0

        if not timestamp_min or not timestamp_max:
            score = 50.0
            issues = [{"问题": "缺少可解析的时间字段"}]
            confidence = 0.45
        elif required_days:
            score = rate_to_score(min(span_days / required_days, 1.0))
            issues = [] if span_days >= required_days else [{"要求覆盖天数": required_days, "实际覆盖天数": span_days}]
            confidence = 0.82
        else:
            score = 100.0 if span_days > 0 else 60.0
            issues = []
            confidence = 0.55

        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"最早时间": timestamp_min, "最新时间": timestamp_max, "时间覆盖天数": span_days, "最低覆盖天数要求": required_days},
            score=clamp_score(score),
            risk_level=risk_level(score),
            evidence=[f"数据时间范围覆盖 {span_days} 天；配置的最低覆盖要求为 {required_days or '未配置'}。"],
            sample_issues=issues,
            confidence=confidence,
            recommendations=["补充不同时间窗口的数据，或在 manifest 中配置 minimum_time_span_days。"] if issues else [],
        )
