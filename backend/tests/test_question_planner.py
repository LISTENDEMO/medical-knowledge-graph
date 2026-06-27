import unittest

from backend.app.question_planner import plan_question


class QuestionPlannerTest(unittest.TestCase):
    def test_plans_disease_symptom_question(self):
        plan = plan_question("百日咳有什么症状？")

        self.assertEqual("disease_relations", plan.intent)
        self.assertEqual("百日咳", plan.entity)
        self.assertEqual(["HAS_SYMPTOM"], plan.relationships)

    def test_plans_disease_drug_and_check_question(self):
        plan = plan_question("百日咳需要做什么检查，推荐什么药？")

        self.assertEqual("disease_relations", plan.intent)
        self.assertEqual("百日咳", plan.entity)
        self.assertEqual(["NEED_CHECK", "RECOMMEND_DRUG"], plan.relationships)

    def test_plans_symptom_reverse_question(self):
        plan = plan_question("咳嗽低热可能是什么病？")

        self.assertEqual("symptom_reverse", plan.intent)
        self.assertEqual(["咳嗽", "低热"], plan.symptoms)

    def test_defaults_to_disease_overview(self):
        plan = plan_question("百日咳")

        self.assertEqual("disease_overview", plan.intent)
        self.assertEqual("百日咳", plan.entity)


if __name__ == "__main__":
    unittest.main()
