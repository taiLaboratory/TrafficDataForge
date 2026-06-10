import unittest

from dataeval.core.models import DatasetManifest
from dataeval.operators.data_quality.annotation_compliance import AnnotationComplianceOperator
from dataeval.operators.data_quality.cleanliness import TextNoiseOperator
from dataeval.operators.data_quality.consistency import ContentConsistencyOperator
from dataeval.operators.data_quality.safety import SensitiveAttributeExposureOperator
from dataeval.spec.operator_config import load_operator_config


class OperatorConfigTest(unittest.TestCase):
    def test_operator_defaults_config_is_loaded(self):
        config = load_operator_config()
        self.assertIn("documentation", config)
        self.assertIn("data_quality", config)
        self.assertIn("model_application", config)

    def test_content_consistency_uses_shared_default_keywords_and_field_detection(self):
        manifest = DatasetManifest(
            dataset_id="demo",
            name="demo",
            dataset_type="结构化事件数据集",
            domain="浙江交通",
            files=[],
            labels={"field": "event_type", "classes": ["事故"]},
            expectations={},
        )
        profile = {
            "expected_fields": ["event_type", "description"],
            "rows_for_analysis": [{"event_type": "事故", "description": "路段发生追尾碰撞，正在处置"}],
        }

        result = ContentConsistencyOperator().evaluate(manifest, profile)

        self.assertEqual(result.raw_values["文本字段"], ["description"])
        self.assertEqual(result.score, 100.0)

    def test_text_noise_manifest_override_takes_priority_over_shared_default(self):
        manifest = DatasetManifest(
            dataset_id="demo",
            name="demo",
            dataset_type="文本数据集",
            domain="通用",
            files=[],
            expectations={"min_text_length": 3},
        )
        profile = {
            "expected_fields": ["description"],
            "rows_for_analysis": [{"description": "太短"}],
        }

        result = TextNoiseOperator().evaluate(manifest, profile)

        self.assertEqual(result.raw_values["文本字段"], ["description"])
        self.assertEqual(result.raw_values["异常短文本数"], 1)
        self.assertLess(result.score, 100.0)

    def test_sensitive_attribute_exposure_uses_shared_keyword_config(self):
        manifest = DatasetManifest(
            dataset_id="demo",
            name="demo",
            dataset_type="结构化数据集",
            domain="通用",
            files=[],
            expectations={},
        )
        profile = {
            "expected_fields": ["phone_number", "event_desc"],
            "non_empty_by_field": {"phone_number": 4, "event_desc": 4},
            "sample_count": 4,
        }

        result = SensitiveAttributeExposureOperator().evaluate(manifest, profile)

        self.assertEqual(len(result.sample_issues), 1)
        self.assertEqual(result.sample_issues[0]["字段"], "phone_number")

    def test_annotation_compliance_uses_configurable_coverage_threshold(self):
        manifest = DatasetManifest(
            dataset_id="demo",
            name="demo",
            dataset_type="结构化数据集",
            domain="通用",
            files=[],
            expectations={"minimum_label_coverage": 0.5},
        )
        profile = {
            "label_field": "label",
            "sample_count": 4,
            "label_counts": {"正常": 2},
            "invalid_labels": [],
        }

        result = AnnotationComplianceOperator().evaluate(manifest, profile)

        self.assertEqual(result.recommendations, [])


if __name__ == "__main__":
    unittest.main()
