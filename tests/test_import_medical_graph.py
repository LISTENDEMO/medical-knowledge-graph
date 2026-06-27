import json
import tempfile
import unittest
from pathlib import Path

from src.import_medical_graph import collect_graph_stats, iter_json_lines


class ImportMedicalGraphTest(unittest.TestCase):
    def test_iter_json_lines_reads_utf8_json_lines(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "sample.json"
            path.write_text(
                json.dumps({"name": "甲病"}, ensure_ascii=False)
                + "\n"
                + "\n"
                + json.dumps({"name": "乙病"}, ensure_ascii=False)
                + "\n",
                encoding="utf-8",
            )

            rows = list(iter_json_lines(path, encoding="utf-8"))

        self.assertEqual(["甲病", "乙病"], [row["name"] for row in rows])

    def test_collect_graph_stats_counts_records_nodes_and_relationships(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "sample.json"
            rows = [
                {"_id": {"$oid": "1"}, "name": "甲病", "symptom": ["咳嗽"], "check": ["血常规"]},
                {"_id": {"$oid": "2"}, "name": "乙病", "symptom": ["咳嗽"], "recommand_drug": ["药A"]},
            ]
            path.write_text(
                "\n".join(json.dumps(row, ensure_ascii=False) for row in rows),
                encoding="utf-8",
            )

            stats = collect_graph_stats(path, encoding="utf-8")

        self.assertEqual(2, stats["diseases"])
        self.assertEqual(3, stats["unique_target_nodes"])
        self.assertEqual(4, stats["relationships"])
        self.assertEqual({"Symptom": 1, "Check": 1, "Drug": 1}, stats["labels"])
        self.assertEqual(
            {"HAS_SYMPTOM": 2, "NEED_CHECK": 1, "RECOMMEND_DRUG": 1},
            stats["relationship_types"],
        )


if __name__ == "__main__":
    unittest.main()
