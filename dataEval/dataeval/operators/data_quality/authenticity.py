from __future__ import annotations

from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.helpers import build_result


class AuthenticityTraceabilityOperator(QualityOperator):
    operator_id = "DQ-009-OP-001"
    operator_name = "来源说明与样本标识可追溯检查算子"
    metric_id = "DQ-009"
    metric_name = "内容真实性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        source_text = str(manifest.documentation.get("construction_process", {}).get("source", "")).strip()
        collection_method = str(manifest.documentation.get("construction_process", {}).get("collection_method", "")).strip()
        id_field = manifest.expectations.get("id_field") or _infer_id_field(profile.get("expected_fields", []))
        sample_count = profile.get("sample_count", 0)
        non_empty = profile.get("non_empty_by_field", {}).get(id_field, 0) if id_field else 0
        unique_count = profile.get("unique_by_field", {}).get(id_field, 0) if id_field else 0

        source_score = 1.0 if source_text and collection_method else 0.0
        id_completeness = non_empty / sample_count if sample_count and id_field else 0.0
        id_uniqueness = unique_count / non_empty if non_empty else 0.0
        score = rate_to_score((source_score + id_completeness + id_uniqueness) / 3)
        issues = []
        if not source_text or not collection_method:
            issues.append({"问题": "建设过程缺少数据来源或采集方法说明"})
        if id_field and unique_count < non_empty:
            issues.append({"字段": id_field, "问题": "样本标识存在重复", "非空数量": non_empty, "唯一数量": unique_count})
        if id_field and non_empty < sample_count:
            issues.append({"字段": id_field, "问题": "样本标识存在缺失", "非空数量": non_empty, "样本总数": sample_count})

        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={
                "数据来源说明": source_text,
                "采集方法说明": collection_method,
                "样本标识字段": id_field,
                "标识完整率": id_completeness,
                "标识唯一率": id_uniqueness,
            },
            score=score,
            risk_level=risk_level(score),
            evidence=[f"来源说明完整度 {source_score:.0%}；样本标识完整率 {id_completeness:.2%}，唯一率 {id_uniqueness:.2%}。"],
            sample_issues=issues[:20],
            confidence=0.7,
            recommendations=["补充数据来源、采集方法和稳定唯一的样本标识字段。"] if issues else [],
        )


def _infer_id_field(fields: list[str]) -> str | None:
    for field in fields:
        lowered = field.lower()
        if lowered == "id" or lowered.endswith("_id") or "编号" in field or "标识" in field:
            return field
    return None
