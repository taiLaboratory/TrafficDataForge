from __future__ import annotations

from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.config import get_manifest_expectation, get_text_fields
from dataeval.operators.helpers import build_result


class ContentConsistencyOperator(QualityOperator):
    operator_id = "DQ-010-OP-001"
    operator_name = "标签与文本描述一致性规则检查算子"
    metric_id = "DQ-010"
    metric_name = "内容一致性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        label_field = manifest.labels.get("field")
        text_fields = get_text_fields(manifest, profile, label_field=label_field)
        keywords = get_manifest_expectation(
            manifest,
            "label_keywords",
            "data_quality",
            "consistency",
            "label_keywords",
            default={},
        )
        checked = 0
        matched = 0
        issues = []

        for row_index, row in enumerate(profile.get("rows_for_analysis", []), start=1):
            label = str(row.get(label_field, "")).strip() if label_field else ""
            label_keywords = keywords.get(label, [label] if label else [])
            if not label or not label_keywords:
                continue
            checked += 1
            text = " ".join(str(row.get(field, "")) for field in text_fields).lower()
            normalized_keywords = [str(keyword).lower() for keyword in label_keywords if keyword]
            if any(keyword in text for keyword in normalized_keywords):
                matched += 1
            else:
                issues.append({"row": row_index, "标签": label, "检查字段": text_fields, "问题": "描述文本未命中该标签的关键词"})

        consistency_rate = matched / checked if checked else 0
        score = rate_to_score(consistency_rate)
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"检查样本数": checked, "一致样本数": matched, "一致率": consistency_rate, "文本字段": text_fields},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"标签与文本描述规则一致率为 {consistency_rate:.2%}。"],
            sample_issues=issues[:20],
            confidence=0.65,
            recommendations=["补充 label_keywords 配置，或修正标签与描述不一致样本。"] if issues else [],
        )
