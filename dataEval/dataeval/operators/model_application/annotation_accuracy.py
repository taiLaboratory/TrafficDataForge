from __future__ import annotations

from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.helpers import build_result


class AnnotationAccuracyProxyOperator(QualityOperator):
    operator_id = "MA-016-OP-001"
    operator_name = "关键标注要素完整性代理检查算子"
    metric_id = "MA-016"
    metric_name = "标注准确性"
    dimension = "model_application"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        key_fields = manifest.expectations.get("annotation_key_fields") or _default_key_fields(manifest, profile)
        sample_count = profile.get("sample_count", 0)
        total_cells = sample_count * len(key_fields)
        missing = sum(profile.get("missing_by_field", {}).get(field, 0) for field in key_fields)
        invalid_label_count = len(profile.get("invalid_labels", []))
        completeness = 1.0 - (missing / total_cells if total_cells else 1.0)
        label_accuracy_proxy = 1.0 - (invalid_label_count / sample_count if sample_count else 1.0)
        score = rate_to_score((completeness + label_accuracy_proxy) / 2)
        issues = []
        if missing:
            issues.append({"检查字段": key_fields, "缺失单元格数": missing})
        issues.extend(profile.get("invalid_labels", [])[:20])

        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={
                "关键标注字段": key_fields,
                "关键字段完整率": completeness,
                "非法标签数": invalid_label_count,
                "标注准确性代理得分": label_accuracy_proxy,
            },
            score=score,
            risk_level=risk_level(score),
            evidence=[f"关键标注字段完整率为 {completeness:.2%}；标签合法性代理为 {label_accuracy_proxy:.2%}。"],
            sample_issues=issues[:20],
            confidence=0.6,
            recommendations=["接入黄金标准集或人工抽检结果后，可升级为 Accuracy/F1/EM 等精确评估。"] if issues else [],
        )


def _default_key_fields(manifest: DatasetManifest, profile: dict[str, Any]) -> list[str]:
    fields = []
    label_field = manifest.labels.get("field")
    if label_field:
        fields.append(label_field)
    for field in profile.get("required_fields", []):
        if field not in fields:
            fields.append(field)
    return fields
