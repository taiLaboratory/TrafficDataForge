from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from dataeval.core.models import DatasetManifest, OperatorResult


class QualityOperator(ABC):
    operator_id: str
    operator_name: str
    metric_id: str
    metric_name: str
    dimension: str

    @abstractmethod
    def evaluate(self, manifest: DatasetManifest, profile: dict[str, Any]) -> OperatorResult:
        raise NotImplementedError
