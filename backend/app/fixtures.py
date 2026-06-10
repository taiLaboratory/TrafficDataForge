from __future__ import annotations

from app.models import FixtureDataset


FIXTURE_DATASETS: dict[str, FixtureDataset] = {
    "fixtures/yolo_dataset": {
        "datasetId": "fixtures-yolo-dataset",
        "primaryFormat": "yolo",
        "mediaSummary": {
            "primaryMediaType": "image",
            "mediaTypes": ["image"],
            "totalFiles": 3,
        },
        "annotationSummary": {
            "annotationTypes": ["bbox"],
            "taskFamilies": ["detection"],
            "annotatedItems": 2,
        },
        "structureSummary": {
            "rootEntries": ["data.yaml", "images/", "labels/"],
            "splits": ["train"],
            "hasConfigFile": True,
        },
        "sampleFiles": [
            "images/train/sample_001.jpg",
            "images/train/sample_002.jpg",
            "labels/train/sample_001.txt",
        ],
        "warnings": [],
        "detectedFormatCandidates": [
            {
                "id": "yolo",
                "confidence": 0.99,
                "reasons": [
                    "Found YOLO-style label text files paired with image assets.",
                    "Detected a dataset config file and images/labels directory layout.",
                ],
            }
        ],
    }
}
