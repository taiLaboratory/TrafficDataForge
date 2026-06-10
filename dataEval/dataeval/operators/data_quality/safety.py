from __future__ import annotations

import re
from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.config import get_manifest_expectation
from dataeval.operators.helpers import build_result


PII_PATTERNS = [
    ("疑似手机号", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    ("疑似身份证号", re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")),
]


class SafetyComplianceOperator(QualityOperator):
    operator_id = "DQ-006-OP-001"
    operator_name = "敏感内容与隐私泄露规则检查算子"
    metric_id = "DQ-006"
    metric_name = "安全规范性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        terms = get_manifest_expectation(
            manifest,
            "risk_terms",
            "data_quality",
            "safety",
            "risk_terms",
            default=[],
        )
        issues = []
        rows = profile.get("rows_for_analysis", [])
        for row_index, row in enumerate(rows, start=1):
            text = " ".join(str(value) for value in row.values() if value is not None)
            matched_terms = [term for term in terms if term and term in text]
            matched_patterns = [name for name, pattern in PII_PATTERNS if pattern.search(text)]
            if matched_terms or matched_patterns:
                issues.append(
                    {
                        "row": row_index,
                        "命中风险词": matched_terms,
                        "命中隐私模式": matched_patterns,
                    }
                )

        sample_count = max(profile.get("sample_count", 0), 1)
        risk_rate = len(issues) / sample_count
        score = rate_to_score(risk_rate, inverse=True)
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"命中风险样本数": len(issues), "抽检样本数": len(rows), "风险样本占比": risk_rate},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"在 {len(rows)} 条可分析样本中命中 {len(issues)} 条安全风险样本。"],
            sample_issues=issues[:20],
            confidence=0.75,
            recommendations=["清理敏感、违法违规或隐私泄露内容，并补充人工复核。"] if issues else [],
        )


class SensitiveAttributeExposureOperator(QualityOperator):
    operator_id = "DQ-006-OP-002"
    operator_name = "敏感属性字段暴露检查算子"
    metric_id = "DQ-006"
    metric_name = "安全规范性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        configured = set(manifest.expectations.get("sensitive_fields", []))
        default_keywords = get_manifest_expectation(
            manifest,
            "sensitive_field_keywords",
            "data_quality",
            "safety",
            "sensitive_field_keywords",
            default=[],
        )
        exposed_fields = []
        for field in profile.get("expected_fields", []):
            lowered = field.lower()
            if field in configured or any(keyword in lowered or keyword in field for keyword in default_keywords):
                fill_rate = profile.get("non_empty_by_field", {}).get(field, 0) / profile.get("sample_count", 1)
                exposed_fields.append({"字段": field, "填充率": fill_rate})
        exposure_rate = len(exposed_fields) / len(profile.get("expected_fields", [])) if profile.get("expected_fields") else 0
        score = rate_to_score(exposure_rate, inverse=True)
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"敏感属性字段": exposed_fields, "敏感字段比例": exposure_rate},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"识别到 {len(exposed_fields)} 个潜在敏感属性字段。"],
            sample_issues=exposed_fields[:20],
            confidence=0.7,
            recommendations=["对敏感属性字段做脱敏、最小化采集或权限隔离。"] if exposed_fields else [],
        )
