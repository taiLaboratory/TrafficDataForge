from __future__ import annotations

import math
from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.config import get_manifest_expectation
from dataeval.operators.helpers import build_result


class DiversityOperator(QualityOperator):
    operator_id = "MA-013-OP-001"
    operator_name = "类别覆盖率与分布熵检查算子"
    metric_id = "MA-013"
    metric_name = "内容多样性"
    dimension = "model_application"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        expected_labels = manifest.labels.get("classes", [])
        counts = profile["label_counts"]
        observed = len(counts)
        coverage = observed / len(expected_labels) if expected_labels else 0
        entropy_score = _normalized_entropy(list(counts.values()))
        score = rate_to_score((coverage + entropy_score) / 2 if expected_labels else entropy_score)
        missing = sorted(set(expected_labels) - set(counts))
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"类别样本分布": counts, "类别覆盖率": coverage, "归一化分布熵": entropy_score, "缺失类别": missing},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"已覆盖预期类别 {observed}/{len(expected_labels)} 个。", f"归一化类别分布熵为 {entropy_score:.2%}。"],
            sample_issues=[{"缺失类别": item} for item in missing],
            confidence=0.85 if expected_labels else 0.55,
            recommendations=["补充缺失类别或长尾类别样本。"] if missing else [],
        )


class LexicalDiversityOperator(QualityOperator):
    operator_id = "MA-013-OP-002"
    operator_name = "文本词汇多样性检查算子"
    metric_id = "MA-013"
    metric_name = "内容多样性"
    dimension = "model_application"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        token_count = profile.get("text_token_count", 0)
        unique_count = profile.get("unique_text_token_count", 0)
        diversity = unique_count / token_count if token_count else 0
        target = get_manifest_expectation(
            manifest,
            "minimum_lexical_diversity",
            "model_application",
            "diversity",
            "minimum_lexical_diversity",
            default=0.35,
        )
        score = rate_to_score(min(diversity / target, 1.0) if token_count and target else 0)
        issues = [] if diversity >= target or not token_count else [{"要求词汇多样性": target, "实际词汇多样性": diversity}]
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"文本Token总数": token_count, "唯一Token数": unique_count, "词汇多样性": diversity, "目标阈值": target},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"文本词汇多样性为 {diversity:.2%}，目标阈值为 {target:.2%}。"],
            sample_issues=issues,
            confidence=0.7 if token_count else 0.35,
            recommendations=["补充不同主题、表达方式和语义场景的文本样本。"] if issues else [],
        )


def _normalized_entropy(values: list[int]) -> float:
    total = sum(values)
    if total <= 0 or len(values) <= 1:
        return 0.0
    entropy = 0.0
    for value in values:
        p = value / total
        entropy -= p * math.log(p)
    return entropy / math.log(len(values))
