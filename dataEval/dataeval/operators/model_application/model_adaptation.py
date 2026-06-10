from __future__ import annotations

from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.config import get_manifest_expectation
from dataeval.operators.helpers import build_result


class ModelAdaptationProxyOperator(QualityOperator):
    operator_id = "MA-017-OP-001"
    operator_name = "训练可用性与任务适配代理检查算子"
    metric_id = "MA-017"
    metric_name = "模型适配性"
    dimension = "model_application"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        sample_count = profile.get("sample_count", 0)
        readable_files = sum(1 for item in profile.get("files", []) if item.get("readable"))
        file_count = len(profile.get("files", []))
        readable_rate = readable_files / file_count if file_count else 0

        required_fields = profile.get("required_fields", [])
        total_required_cells = sample_count * len(required_fields)
        missing_required = sum(profile.get("missing_by_field", {}).get(field, 0) for field in required_fields)
        required_completeness = 1.0 - (missing_required / total_required_cells if total_required_cells else 0)

        minimum = manifest.expectations.get("minimum_samples", 0)
        scale_rate = min(sample_count / minimum, 1.0) if minimum else 1.0
        label_field = manifest.labels.get("field")
        label_ready = 1.0 if not label_field or profile.get("label_counts") else 0.0

        score = rate_to_score((readable_rate + required_completeness + scale_rate + label_ready) / 4)
        issues = []
        if readable_rate < 1:
            issues.append({"问题": "存在不可读取文件", "可读取文件数": readable_files, "文件总数": file_count})
        if missing_required:
            issues.append({"问题": "训练关键字段存在缺失", "缺失必填单元格数": missing_required})
        if scale_rate < 1:
            issues.append({"问题": "样本规模未达到训练门槛", "最低样本数": minimum, "实际样本数": sample_count})
        if label_ready < 1:
            issues.append({"问题": "未检测到可用于监督任务的标签分布"})

        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={
                "文件可读率": readable_rate,
                "必填字段完整率": required_completeness,
                "样本规模达标率": scale_rate,
                "标签可用性": label_ready,
                "平均文本长度": profile.get("average_text_length", 0),
            },
            score=score,
            risk_level=risk_level(score),
            evidence=[
                f"文件可读率 {readable_rate:.2%}，必填字段完整率 {required_completeness:.2%}，样本规模达标率 {scale_rate:.2%}。"
            ],
            sample_issues=issues[:20],
            confidence=0.65,
            recommendations=["接入下游 Benchmark、PPL、BLEU/ROUGE 或训练验证后，可升级为真实模型适配性评估。"] if issues else [],
        )


class TextLengthSuitabilityOperator(QualityOperator):
    operator_id = "MA-017-OP-002"
    operator_name = "文本长度适配性检查算子"
    metric_id = "MA-017"
    metric_name = "模型适配性"
    dimension = "model_application"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        average_tokens = profile.get("average_text_token_count", 0)
        min_tokens = get_manifest_expectation(
            manifest,
            "min_average_text_tokens",
            "model_application",
            "model_adaptation",
            "min_average_text_tokens",
            default=2,
        )
        max_tokens = get_manifest_expectation(
            manifest,
            "max_average_text_tokens",
            "model_application",
            "model_adaptation",
            "max_average_text_tokens",
            default=256,
        )
        if average_tokens <= 0:
            score = 50.0
            issues = [{"问题": "未检测到可用于长度评估的文本Token"}]
        elif average_tokens < min_tokens:
            score = rate_to_score(average_tokens / min_tokens if min_tokens else 1.0)
            issues = [{"问题": "平均文本长度低于任务适配下限", "平均Token数": average_tokens, "下限": min_tokens}]
        elif average_tokens > max_tokens:
            score = rate_to_score(max_tokens / average_tokens if average_tokens else 0.0)
            issues = [{"问题": "平均文本长度高于任务适配上限", "平均Token数": average_tokens, "上限": max_tokens}]
        else:
            score = 100.0
            issues = []

        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"平均文本Token数": average_tokens, "适配下限": min_tokens, "适配上限": max_tokens},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"平均文本Token数为 {average_tokens:.2f}，适配区间为 [{min_tokens}, {max_tokens}]。"],
            sample_issues=issues,
            confidence=0.68 if average_tokens else 0.4,
            recommendations=["根据模型上下文窗口、任务输入格式和训练目标调整样本长度。"] if issues else [],
        )
