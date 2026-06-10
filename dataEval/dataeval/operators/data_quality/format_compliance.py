from __future__ import annotations

from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.helpers import build_result


class FormatComplianceOperator(QualityOperator):
    operator_id = "DQ-005-OP-001"
    operator_name = "文件可读性与Schema一致性检查算子"
    metric_id = "DQ-005"
    metric_name = "格式规范性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        files = profile["files"]
        readable = sum(1 for item in files if item.get("readable"))
        schema_fields = set(profile["expected_fields"])
        field_matches = sum(
            1 for item in files if schema_fields and schema_fields.issubset(set(item.get("fields", [])))
        )
        file_score = readable / len(files) if files else 0
        schema_score = field_matches / len(files) if files and schema_fields else file_score
        score = rate_to_score((file_score + schema_score) / 2)
        issues = [
            {"文件": item["path"], "问题": item.get("error", "文件字段未完全匹配清单Schema。")}
            for item in files
            if not item.get("readable") or (schema_fields and not schema_fields.issubset(set(item.get("fields", []))))
        ]
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"可读取文件数": readable, "文件总数": len(files), "Schema匹配文件数": field_matches},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"可读取文件 {readable}/{len(files)} 个。", f"Schema匹配文件 {field_matches}/{len(files)} 个。"],
            sample_issues=issues[:20],
            confidence=0.95,
            recommendations=["修复不可读取文件，或让数据字段与清单Schema保持一致。"] if issues else [],
        )


class SchemaTypeComplianceOperator(QualityOperator):
    operator_id = "DQ-005-OP-002"
    operator_name = "Schema字段类型一致率检查算子"
    metric_id = "DQ-005"
    metric_name = "格式规范性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        sample_count = profile["sample_count"]
        expected_fields = profile["expected_fields"]
        total_cells = sample_count * len(expected_fields)
        violations = profile.get("type_violations", [])
        violation_count = len(violations)
        score = rate_to_score(violation_count / total_cells if total_cells else 0, inverse=True)
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"类型违规单元格数": violation_count, "检查单元格总数": total_cells, "类型违规率": violation_count / total_cells if total_cells else 0},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"Schema 字段类型违规率为 {violation_count / total_cells:.2%}。" if total_cells else "未配置可检查的 Schema 字段。"],
            sample_issues=violations[:20],
            confidence=0.9 if expected_fields else 0.5,
            recommendations=["修正字段类型，或更新 manifest.schema 中的字段类型定义。"] if violations else [],
        )
