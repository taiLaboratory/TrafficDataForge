from __future__ import annotations

from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.config import get_manifest_expectation
from dataeval.operators.helpers import build_result


class ScaleCompletenessOperator(QualityOperator):
    operator_id = "MA-014-OP-001"
    operator_name = "样本规模门槛检查算子"
    metric_id = "MA-014"
    metric_name = "规模完整性"
    dimension = "model_application"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        minimum = manifest.expectations.get("minimum_samples", 0)
        sample_count = profile["sample_count"]
        score = rate_to_score(min(sample_count / minimum, 1.0) if minimum else 1.0)
        issue = [] if sample_count >= minimum else [{"要求样本数": minimum, "实际样本数": sample_count}]
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"实际样本数": sample_count, "最低样本数要求": minimum},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"数据集包含 {sample_count} 条样本；配置的最低要求为 {minimum} 条。"],
            sample_issues=issue,
            confidence=0.9,
            recommendations=["根据目标应用场景补充样本规模。"] if issue else [],
        )


class TokenScaleCompletenessOperator(QualityOperator):
    operator_id = "MA-014-OP-002"
    operator_name = "Token规模门槛检查算子"
    metric_id = "MA-014"
    metric_name = "规模完整性"
    dimension = "model_application"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        minimum = manifest.expectations.get("minimum_tokens")
        token_count = profile.get("text_token_count", 0)
        if minimum:
            pass_rate = min(token_count / minimum, 1.0)
            score = rate_to_score(pass_rate)
            issues = [] if token_count >= minimum else [{"最低Token数要求": minimum, "实际Token数": token_count}]
            confidence = 0.82
        else:
            score = 100.0 if token_count else 0.0
            issues = [] if token_count else [{"问题": "未检测到可统计的文本Token"}]
            confidence = 0.5
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"文本Token总数": token_count, "最低Token数要求": minimum},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"当前文本Token总数为 {token_count}；配置的最低要求为 {minimum or '未配置'}。"],
            sample_issues=issues,
            confidence=confidence,
            recommendations=["按训练或评测目标补充文本规模，并在 manifest 中配置 minimum_tokens。"] if issues else [],
        )


class LongTailDistributionOperator(QualityOperator):
    operator_id = "MA-014-OP-003"
    operator_name = "类别长尾分布检查算子"
    metric_id = "MA-014"
    metric_name = "规模完整性"
    dimension = "model_application"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        counts = profile.get("label_counts", {})
        if not counts:
            score = 60.0
            balance_ratio = 0.0
            issues = [{"问题": "未检测到标签分布，无法判断长尾类别"}]
            confidence = 0.45
        else:
            max_count = max(counts.values())
            min_count = min(counts.values())
            balance_ratio = min_count / max_count if max_count else 0.0
            threshold = get_manifest_expectation(
                manifest,
                "minimum_class_balance_ratio",
                "model_application",
                "scale_completeness",
                "minimum_class_balance_ratio",
                default=0.2,
            )
            score = rate_to_score(min(balance_ratio / threshold, 1.0) if threshold else balance_ratio)
            issues = [
                {"类别": label, "样本数": count, "问题": "低于头部类别样本数的长尾阈值"}
                for label, count in counts.items()
                if max_count and count / max_count < threshold
            ]
            confidence = 0.78
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"类别样本分布": counts, "最小/最大类别样本比": balance_ratio},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"最小类别与最大类别样本量比例为 {balance_ratio:.2%}。"],
            sample_issues=issues[:20],
            confidence=confidence,
            recommendations=["补充长尾类别样本，或按业务目标进行分层采样。"] if issues else [],
        )
