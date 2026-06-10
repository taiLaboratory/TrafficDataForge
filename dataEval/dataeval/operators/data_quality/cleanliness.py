from __future__ import annotations

import re
from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult
from dataeval.core.scoring import rate_to_score, risk_level
from dataeval.operators.base import QualityOperator
from dataeval.operators.config import get_manifest_expectation, get_text_fields
from dataeval.operators.helpers import build_result


class CleanlinessOperator(QualityOperator):
    operator_id = "DQ-012-OP-001"
    operator_name = "完全重复样本率检查算子"
    metric_id = "DQ-012"
    metric_name = "内容干净性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        duplicate_rate = profile["duplicate_rate"]
        recommendation_threshold = get_manifest_expectation(
            manifest,
            "duplicate_recommendation_threshold",
            "data_quality",
            "cleanliness",
            "duplicate_recommendation_threshold",
            default=0.02,
        )
        score = rate_to_score(duplicate_rate, inverse=True)
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"重复样本数": profile["duplicate_rows"], "重复率": duplicate_rate},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"完全重复样本率为 {duplicate_rate:.2%}。"],
            sample_issues=[],
            confidence=0.9,
            recommendations=["对重复样本进行去重处理。"] if duplicate_rate > recommendation_threshold else [],
        )


class TextNoiseOperator(QualityOperator):
    operator_id = "DQ-012-OP-002"
    operator_name = "空白文本与异常短文本检查算子"
    metric_id = "DQ-012"
    metric_name = "内容干净性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        text_fields = get_text_fields(manifest, profile)
        min_length = get_manifest_expectation(
            manifest,
            "min_text_length",
            "data_quality",
            "cleanliness",
            "min_text_length",
            default=2,
        )
        rows = profile.get("rows_for_analysis", [])
        checked = 0
        issues = []
        for row_index, row in enumerate(rows, start=1):
            for field in text_fields:
                value = str(row.get(field, "")).strip()
                if not value:
                    continue
                checked += 1
                if len(value) < min_length:
                    issues.append({"row": row_index, "field": field, "value": value, "问题": "文本长度低于阈值"})
        noise_rate = len(issues) / checked if checked else 0
        score = rate_to_score(noise_rate, inverse=True)
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"文本字段": text_fields, "检查文本数": checked, "异常短文本数": len(issues), "异常短文本率": noise_rate},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"异常短文本率为 {noise_rate:.2%}。"],
            sample_issues=issues[:20],
            confidence=0.75 if text_fields else 0.45,
            recommendations=["清理空白、乱码或过短文本样本，并按任务需要配置 min_text_length。"] if issues else [],
        )


class NearDuplicateTextOperator(QualityOperator):
    operator_id = "DQ-012-OP-003"
    operator_name = "近似重复文本检查算子"
    metric_id = "DQ-012"
    metric_name = "内容干净性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        text_fields = get_text_fields(manifest, profile)
        threshold = get_manifest_expectation(
            manifest,
            "near_duplicate_threshold",
            "data_quality",
            "cleanliness",
            "near_duplicate_threshold",
            default=0.85,
        )
        rows = profile.get("rows_for_analysis", [])
        signatures = []
        issues = []
        for row_index, row in enumerate(rows, start=1):
            tokens = set(_tokenize(" ".join(str(row.get(field, "")) for field in text_fields)))
            if not tokens:
                continue
            for prev_index, prev_tokens in signatures:
                similarity = _jaccard(tokens, prev_tokens)
                if similarity >= threshold:
                    issues.append({"row": row_index, "相似行": prev_index, "Jaccard相似度": round(similarity, 4)})
                    break
            signatures.append((row_index, tokens))
        near_duplicate_rate = len(issues) / len(signatures) if signatures else 0
        score = rate_to_score(near_duplicate_rate, inverse=True)
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"文本字段": text_fields, "检查文本数": len(signatures), "近似重复数": len(issues), "近似重复率": near_duplicate_rate},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"近似重复文本率为 {near_duplicate_rate:.2%}。"],
            sample_issues=issues[:20],
            confidence=0.68 if text_fields else 0.4,
            recommendations=["对高相似文本进行去重或聚类抽样。"] if issues else [],
        )


class TextInformationEntropyOperator(QualityOperator):
    operator_id = "DQ-012-OP-004"
    operator_name = "文本信息熵检查算子"
    metric_id = "DQ-012"
    metric_name = "内容干净性"
    dimension = "data_quality"

    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        token_count = profile.get("text_token_count", 0)
        unique_count = profile.get("unique_text_token_count", 0)
        diversity = unique_count / token_count if token_count else 0
        target = get_manifest_expectation(
            manifest,
            "information_entropy_target",
            "data_quality",
            "cleanliness",
            "information_entropy_target",
            default=0.35,
        )
        issue_threshold = get_manifest_expectation(
            manifest,
            "information_entropy_issue_threshold",
            "data_quality",
            "cleanliness",
            "information_entropy_issue_threshold",
            default=0.1,
        )
        score = rate_to_score(min(diversity / target, 1.0) if token_count and target else 0)
        issue = [] if diversity >= issue_threshold or not token_count else [{"问题": "词项多样性偏低", "词项多样性": diversity}]
        return build_result(
            operator_id=self.operator_id,
            operator_name=self.operator_name,
            metric_id=self.metric_id,
            status="已完成",
            raw_values={"文本Token总数": token_count, "唯一Token数": unique_count, "词项多样性": diversity},
            score=score,
            risk_level=risk_level(score),
            evidence=[f"文本词项多样性为 {diversity:.2%}。"],
            sample_issues=issue,
            confidence=0.62 if token_count else 0.35,
            recommendations=["补充更丰富的文本内容，降低模板化或低信息量样本比例。"] if issue else [],
        )


def _tokenize(value: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]", value.lower())


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)
