from __future__ import annotations

from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.helpers import build_result
from dataeval.spec.operator_config import get_operator_config


class ChecklistOperator(QualityOperator):
    dimension = "documentation"
    section: str

    def get_required_items(self) -> dict[str, str]:
        return get_operator_config("documentation", "required_items", self.section, default={})

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        section_data = manifest.documentation.get(self.section, {})
        required_items = self.get_required_items()
        missing = []
        present = []
        for key, label in required_items.items():
            if section_data.get(key):
                present.append(label)
            else:
                missing.append(label)

        total = len(required_items)
        score = rate_to_score(len(present) / total if total else 0)
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"已填写项": present, "缺失项": missing, "已填写数量": len(present), "总项数": total},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"说明文档检查项已填写 {len(present)}/{total} 项。"],
            sample_issues=[{"缺失检查项": item} for item in missing],
            confidence=0.85,
            recommendations=["补充缺失的说明文档字段。"] if missing else [],
        )


class BasicInformationCompletenessOperator(ChecklistOperator):
    operator_id = "DOC-001-OP-001"
    operator_name = "基本信息字段清单检查算子"
    metric_id = "DOC-001"
    metric_name = "基本信息完整性"
    section = "basic_info"


class ContentFeatureCompletenessOperator(ChecklistOperator):
    operator_id = "DOC-002-OP-001"
    operator_name = "内容特征字段清单检查算子"
    metric_id = "DOC-002"
    metric_name = "内容特征完整性"
    section = "content_features"


class ConstructionProcessCompletenessOperator(ChecklistOperator):
    operator_id = "DOC-003-OP-001"
    operator_name = "建设过程字段清单检查算子"
    metric_id = "DOC-003"
    metric_name = "建设过程完整性"
    section = "construction_process"


class ApplicationInstructionCompletenessOperator(ChecklistOperator):
    operator_id = "DOC-004-OP-001"
    operator_name = "应用说明字段清单检查算子"
    metric_id = "DOC-004"
    metric_name = "应用说明完整性"
    section = "application_instruction"
