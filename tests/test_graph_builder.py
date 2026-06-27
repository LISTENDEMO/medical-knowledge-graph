import unittest

from src.graph_builder import build_graph_records


class BuildGraphRecordsTest(unittest.TestCase):
    def test_builds_disease_nodes_and_typed_relationships(self):
        disease = {
            "_id": {"$oid": "abc123"},
            "name": "百日咳",
            "desc": "急性呼吸道传染病",
            "category": ["疾病百科", "儿科", "小儿内科"],
            "prevent": "保持通风",
            "cause": "百日咳杆菌",
            "symptom": ["咳嗽", "低热", "咳嗽"],
            "check": ["血常规"],
            "cure_department": ["儿科", "小儿内科"],
            "cure_way": ["药物治疗"],
            "common_drug": ["百咳静糖浆"],
            "recommand_drug": ["红霉素肠溶片"],
            "drug_detail": ["北京同仁堂百咳静糖浆(百咳静糖浆)"],
            "do_eat": ["小白菜"],
            "not_eat": ["海虾"],
            "recommand_eat": ["排骨汤"],
            "acompany": ["肺不张"],
            "yibao_status": "否",
            "get_prob": "0.5%",
            "get_way": "呼吸道传播",
            "easy_get": "多见于小儿",
            "cure_lasttime": "1-2个月",
            "cured_prob": "98%",
            "cost_money": "1000-4000元",
        }

        records = build_graph_records(disease)

        self.assertEqual(
            records["disease"],
            {
                "id": "abc123",
                "name": "百日咳",
                "desc": "急性呼吸道传染病",
                "category": ["疾病百科", "儿科", "小儿内科"],
                "prevent": "保持通风",
                "cause": "百日咳杆菌",
                "yibao_status": "否",
                "get_prob": "0.5%",
                "get_way": "呼吸道传播",
                "easy_get": "多见于小儿",
                "cure_lasttime": "1-2个月",
                "cured_prob": "98%",
                "cost_money": "1000-4000元",
            },
        )
        self.assertIn({"label": "Symptom", "name": "咳嗽"}, records["nodes"])
        self.assertIn({"label": "Check", "name": "血常规"}, records["nodes"])
        self.assertIn({"label": "Drug", "name": "红霉素肠溶片"}, records["nodes"])
        self.assertIn(
            {"type": "HAS_SYMPTOM", "target_label": "Symptom", "target_name": "咳嗽"},
            records["relationships"],
        )
        self.assertIn(
            {"type": "RECOMMEND_DRUG", "target_label": "Drug", "target_name": "红霉素肠溶片"},
            records["relationships"],
        )
        self.assertEqual(
            1,
            sum(
                1
                for relationship in records["relationships"]
                if relationship["type"] == "HAS_SYMPTOM"
                and relationship["target_name"] == "咳嗽"
            ),
        )

    def test_ignores_empty_values(self):
        records = build_graph_records(
            {
                "_id": {"$oid": "empty1"},
                "name": "空值测试",
                "symptom": ["", "  ", None],
                "check": None,
            }
        )

        self.assertEqual([], records["nodes"])
        self.assertEqual([], records["relationships"])


if __name__ == "__main__":
    unittest.main()
