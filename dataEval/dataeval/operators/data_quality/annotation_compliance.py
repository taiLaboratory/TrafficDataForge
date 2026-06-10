from __future__ import annotations

from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.config import get_manifest_expectation
from dataeval.operators.helpers import build_result


class AnnotationComplianceOperator(QualityOperator):
    operator_id = "DQ-007-OP-001"
    operator_name = "标签覆盖率与枚举值规范检查算子"
    metric_id = "DQ-007"
    metric_name = "标注规范性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        label_field = profile.get("label_field")
        sample_count = profile.get("sample_count", 0)
        label_counts = profile.get("label_counts", {})
        invalid_labels = profile.get("invalid_labels", [])
        labeled_count = sum(label_counts.values())
        coverage = labeled_count / sample_count if sample_count else 0
        valid_rate = 1.0 - (len(invalid_labels) / labeled_count if labeled_count else 0)
        minimum_coverage = get_manifest_expectation(
            manifest,
            "minimum_label_coverage",
            "data_quality",
            "annotation_compliance",
            "minimum_label_coverage",
            default=0.98,
        )
        score = rate_to_score((coverage + valid_rate) / 2 if label_field else 0)
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={
                "标签字段": label_field,
                "已标注样本数": labeled_count,
                "样本总数": sample_count,
                "标注覆盖率": coverage,
                "非法标签数": len(invalid_labels),
                "标签规范率": valid_rate,
            },
            score=score,
            risk_level=risk_level(score),
            evidence=[f"标签覆盖率为 {coverage:.2%}；标签枚举值规范率为 {valid_rate:.2%}。"],
            sample_issues=invalid_labels[:20],
            confidence=0.85 if label_field else 0.45,
            recommendations=["补齐缺失标签，并让标签值与 manifest.labels.classes 保持一致。"]
            if coverage < minimum_coverage or invalid_labels
            else [],
        )


class AnnotationGuidelineCompletenessOperator(QualityOperator):
    operator_id = "DQ-007-OP-002"
    operator_name = "标注规范说明完整性检查算子"
    metric_id = "DQ-007"
    metric_name = "标注规范性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        construction = manifest.documentation.get("construction_process", {})
        required = {
            "annotation_rules": "标注规范",
            "processing_flow": "加工处理流程",
        }
        present = [label for key, label in required.items() if construction.get(key)]
        missing = [label for key, label in required.items() if not construction.get(key)]
        label_classes = manifest.labels.get("classes", [])
        class_ready = 1.0 if label_classes else 0.0
        doc_ready = len(present) / len(required)
        score = rate_to_score((doc_ready + class_ready) / 2)
        issues = [{"缺失项": item} for item in missing]
        if not label_classes:
            issues.append({"缺失项": "标签类别清单"})
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"已填写标注规范项": present, "缺失标注规范项": missing, "标签类别数": len(label_classes)},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"标注规范说明完整度为 {doc_ready:.2%}；标签类别清单配置状态为 {class_ready:.0%}。"],
            sample_issues=issues,
            confidence=0.72,
            recommendations=["补充标注规范、加工流程和标签类别清单。"] if issues else [],
        )
