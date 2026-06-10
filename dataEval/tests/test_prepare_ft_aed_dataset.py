import unittest

from scripts.prepare_ft_aed_dataset import build_event_desc, build_event_id, build_event_type, build_semantic_row


class PrepareFtAedDatasetTest(unittest.TestCase):
    def test_build_event_type_prefers_crash_then_human_anomaly(self):
        self.assertEqual(build_event_type({"crash_record": "1", "human_label": "0"}), "crash")
        self.assertEqual(build_event_type({"crash_record": "0", "human_label": "1"}), "human_anomaly")
        self.assertEqual(build_event_type({"crash_record": "0", "human_label": "0"}), "normal")

    def test_build_event_id_combines_time_and_milemarker(self):
        event_id = build_event_id("2023-10-16 00:00:00", "53.3")
        self.assertEqual(event_id, "ft-aed-20231016T000000-mm-53p3")

    def test_build_semantic_row_adds_evaluation_friendly_fields(self):
        row = {
            "unix_time": "1697414400",
            "milemarker": "53.3",
            "lane1_speed": "78.9",
            "lane1_volume": "1.0",
            "lane1_occ": "2.0",
            "lane2_speed": "69.7",
            "lane2_volume": "1.0",
            "lane2_occ": "3.0",
            "lane3_speed": "69.7",
            "lane3_volume": "2.0",
            "lane3_occ": "3.0",
            "lane4_speed": "70.5",
            "lane4_volume": "3.0",
            "lane4_occ": "2.0",
            "human_label": "0",
            "crash_record": "1",
        }

        semantic_row = build_semantic_row(row, unix_time=1697414400)

        self.assertEqual(semantic_row["event_time"], "2023-10-16 00:00:00")
        self.assertEqual(semantic_row["event_type"], "crash")
        self.assertEqual(semantic_row["event_id"], "ft-aed-20231016T000000-mm-53p3")
        self.assertIn("crash event", semantic_row["event_desc"])
        self.assertIn("milemarker 53.3", semantic_row["event_desc"])
        self.assertIn("lane speeds", semantic_row["event_desc"].lower())
        self.assertIn("traffic state is", semantic_row["event_desc"].lower())

    def test_build_event_desc_mentions_human_anomaly(self):
        row = {
            "milemarker": "57.8",
            "lane1_speed": "60.0",
            "lane1_volume": "2.0",
            "lane1_occ": "4.0",
            "lane2_speed": "61.0",
            "lane2_volume": "3.0",
            "lane2_occ": "5.0",
            "lane3_speed": "62.0",
            "lane3_volume": "4.0",
            "lane3_occ": "6.0",
            "lane4_speed": "63.0",
            "lane4_volume": "5.0",
            "lane4_occ": "7.0",
        }

        event_desc = build_event_desc(row, "2023-10-16 08:30:00", "human_anomaly")

        self.assertIn("human-labeled traffic anomaly", event_desc)
        self.assertIn("2023-10-16 08:30:00", event_desc)


if __name__ == "__main__":
    unittest.main()
