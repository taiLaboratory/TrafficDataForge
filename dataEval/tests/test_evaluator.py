import unittest

from dataeval.core.evaluator import evaluate_manifest
from dataeval.core.manifest import load_manifest


class EvaluatorTest(unittest.TestCase):
    def test_demo_evaluation_generates_scores(self):
        manifest, base_dir = load_manifest("examples/sample_traffic_dataset/manifest.json")
        report = evaluate_manifest(manifest, base_dir)

        self.assertEqual(report.summary["已运行算子数"], 30)
        self.assertEqual(report.summary["样本数"], 12)
        self.assertEqual(report.summary["指标总数"], 17)
        self.assertEqual(report.summary["已覆盖指标数"], 17)
        self.assertGreaterEqual(report.summary["总评分"], 0)
        self.assertLessEqual(report.summary["总评分"], 100)
        self.assertEqual(set(report.dimensions), {"documentation", "data_quality", "model_application"})
        self.assertEqual(len(report.indicators), 17)
        self.assertEqual(report.dimensions["documentation"]["name"], "说明文档指标")
        self.assertEqual(report.profile_summary["样本数"], 12)
        self.assertEqual(report.profile_summary["文件数"], 1)
        self.assertEqual(report.profile_summary["可读文件数"], 1)

    def test_demo_evaluation_supports_operator_subset(self):
        manifest, base_dir = load_manifest("examples/sample_traffic_dataset/manifest.json")
        report = evaluate_manifest(manifest, base_dir, operator_ids=["DOC-001-OP-001", "DQ-005-OP-001"])

        self.assertEqual(report.summary["已运行算子数"], 2)
        self.assertEqual(report.summary["已选择算子数"], 2)
        self.assertEqual(report.summary["已覆盖指标数"], 2)
        self.assertEqual(len(report.operator_results), 2)


if __name__ == "__main__":
    unittest.main()
