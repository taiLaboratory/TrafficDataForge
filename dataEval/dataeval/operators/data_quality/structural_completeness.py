from __future__ import annotations

from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.helpers import build_result


class StructuralCompletenessOperator(QualityOperator):
    operator_id = "DQ-008-OP-001"
    operator_name = "必填字段缺失率检查算子"
    metric_id = "DQ-008"
    metric_name = "结构完整性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        sample_count = profile["sample_count"]
        required_fields = profile["required_fields"]
        total_required_cells = sample_count * len(required_fields)
        missing_required = sum(profile["missing_by_field"].get(field, 0) for field in required_fields)
        missing_rate = missing_required / total_required_cells if total_required_cells else 0
        score = rate_to_score(missing_rate, inverse=True)
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"必填缺失单元格数": missing_required, "必填单元格总数": total_required_cells, "缺失率": missing_rate},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"必填字段缺失率为 {missing_rate:.2%}。"],
            sample_issues=profile["invalid_rows"],
            confidence=0.95,
            recommendations=["补齐必填字段，或调整清单中的必填字段规则。"] if missing_required else [],
        )


class FieldCompletenessOperator(QualityOperator):
    operator_id = "DQ-008-OP-002"
    operator_name = "全字段完整率检查算子"
    metric_id = "DQ-008"
    metric_name = "结构完整性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        sample_count = profile["sample_count"]
        expected_fields = profile["expected_fields"]
        total_cells = sample_count * len(expected_fields)
        missing_cells = sum(profile["missing_by_field"].get(field, 0) for field in expected_fields)
        missing_rate = missing_cells / total_cells if total_cells else 0
        issues = [
            {"字段": field, "缺失数量": count}
            for field, count in sorted(profile["missing_by_field"].items())
            if count > 0
        ]
        score = rate_to_score(missing_rate, inverse=True)
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"缺失单元格数": missing_cells, "检查单元格总数": total_cells, "全字段缺失率": missing_rate},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"全字段缺失率为 {missing_rate:.2%}。"],
            sample_issues=issues[:20],
            confidence=0.9 if expected_fields else 0.5,
            recommendations=["补齐高缺失字段，或将非必要字段从 Schema 中降级为可选说明。"] if issues else [],
        )


class ConstantFieldRatioOperator(QualityOperator):
    operator_id = "DQ-008-OP-003"
    operator_name = "常值字段比例检查算子"
    metric_id = "DQ-008"
    metric_name = "结构完整性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        sample_count = profile["sample_count"]
        expected_fields = profile["expected_fields"]
        constant_fields = []
        for field in expected_fields:
            non_empty = profile.get("non_empty_by_field", {}).get(field, 0)
            unique_count = profile.get("unique_by_field", {}).get(field, 0)
            if sample_count > 1 and non_empty == sample_count and unique_count <= 1:
                constant_fields.append({"字段": field, "非空数量": non_empty, "唯一值数量": unique_count})
        constant_rate = len(constant_fields) / len(expected_fields) if expected_fields else 0
        score = rate_to_score(constant_rate, inverse=True)
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"常值字段数": len(constant_fields), "字段总数": len(expected_fields), "常值字段比例": constant_rate},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"常值字段比例为 {constant_rate:.2%}。"],
            sample_issues=constant_fields[:20],
            confidence=0.82,
            recommendations=["核查常值字段是否为无效字段或采集异常。"] if constant_fields else [],
        )
