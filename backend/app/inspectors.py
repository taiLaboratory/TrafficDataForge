from __future__ import annotations

from copy import deepcopy

from app.fixtures import FIXTURE_DATASETS
from app.models import DatasetInspection


class UnsupportedDatasetPathError(ValueError):
    pass


def inspect_dataset(dataset_path: str) -> DatasetInspection:
    try:
        payload = FIXTURE_DATASETS[dataset_path]
    except KeyError as exc:
        raise UnsupportedDatasetPathError(
            f"Unsupported dataset fixture: {dataset_path}"
        ) from exc

    return DatasetInspection.model_validate(deepcopy(payload))
