from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class DatasetManifest:
    dataset_id: str
    name: str
    dataset_type: str
    domain: str
    files: list[dict[str, Any]]
    documentation: dict[str, Any] = field(default_factory=dict)
    schema: dict[str, Any] = field(default_factory=dict)
    labels: dict[str, Any] = field(default_factory=dict)
    expectations: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OperatorResult:
    operator_id: str
    operator_name: str
    metric_id: str
    metric_name: str
    dimension_id: str
    dimension_name: str
    status: str
    raw_values: dict[str, Any]
    score: float
    risk_level: str
    evidence: list[str]
    sample_issues: list[dict[str, Any]]
    confidence: float
    recommendations: list[str]


@dataclass(frozen=True)
class EvaluationReport:
    dataset: dict[str, Any]
    summary: dict[str, Any]
    dimensions: dict[str, Any]
    indicators: list[dict[str, Any]]
    operator_results: list[dict[str, Any]]
    profile_summary: dict[str, Any] = field(default_factory=dict)
    generated_at: str = ""
