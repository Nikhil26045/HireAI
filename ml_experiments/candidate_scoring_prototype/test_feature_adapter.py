import unittest
from feature_adapter import from_ai_evaluations, from_match_result


class TestFeatureAdapter(unittest.TestCase):
    def test_from_match_result_normal_with_critical_requirements(self):
        match = {
            "score": 75.0,
            "total_weight": 12,
            "matched_weight": 9,
            "matched_requirements": [
                {
                    "requirement_id": "req-1",
                    "requirement_type": "skill",
                    "requirement_name": "Python",
                    "importance": 5,
                },
                {
                    "requirement_id": "req-2",
                    "requirement_type": "skill",
                    "requirement_name": "SQL",
                    "importance": 4,
                },
            ],
            "unmatched_requirements": [
                {
                    "requirement_id": "req-3",
                    "requirement_type": "skill",
                    "requirement_name": "Docker",
                    "importance": 3,
                },
            ],
        }
        features, notes = from_match_result(match)
        self.assertAlmostEqual(features["required_skills_matched"], 0.75)
        self.assertAlmostEqual(features["overall_jd_relevance"], 0.75)
        # 2 critical matched (importance 5 and 4), 0 critical unmatched (Docker is 3)
        self.assertAlmostEqual(features["missing_required_skills"], 0.0)
        self.assertEqual(notes, [])

    def test_from_match_result_no_critical_requirements(self):
        match = {
            "score": 50.0,
            "total_weight": 4,
            "matched_weight": 2,
            "matched_requirements": [
                {
                    "requirement_id": "req-1",
                    "requirement_type": "skill",
                    "requirement_name": "Git",
                    "importance": 2,
                }
            ],
            "unmatched_requirements": [
                {
                    "requirement_id": "req-2",
                    "requirement_type": "skill",
                    "requirement_name": "Linux",
                    "importance": 2,
                }
            ],
        }
        features, notes = from_match_result(match)
        self.assertEqual(features["missing_required_skills"], 0.0)
        self.assertIn("no critical requirements", notes)

    def test_from_match_result_zero_weight_and_empty_requirements(self):
        match = {
            "score": None,
            "total_weight": 0,
            "matched_weight": 0,
            "matched_requirements": [],
            "unmatched_requirements": [],
        }
        features, notes = from_match_result(match)
        self.assertIsNone(features["required_skills_matched"])
        self.assertIsNone(features["missing_required_skills"])
        self.assertIsNone(features["overall_jd_relevance"])
        self.assertEqual(notes, [])

    def test_from_match_result_clamping(self):
        match = {
            "score": 115.0,
            "total_weight": 10,
            "matched_weight": 12,
            "matched_requirements": [],
            "unmatched_requirements": [],
        }
        features, notes = from_match_result(match)
        self.assertEqual(features["required_skills_matched"], 1.0)
        self.assertEqual(features["overall_jd_relevance"], 1.0)
        self.assertEqual(len(notes), 2)

    def test_from_ai_evaluations_normal(self):
        evals = [
            {"relevance_score": 80.0, "communication_score": 90.0},
            {"relevance_score": 70.0, "communication_score": 80.0},
        ]
        features, notes, used = from_ai_evaluations(evals, expected_count=2)
        self.assertAlmostEqual(features["interview_answer_relevance"], 0.75)
        self.assertAlmostEqual(features["communication_assessment"], 0.85)
        self.assertEqual(used, 2)
        self.assertEqual(notes, [])

    def test_from_ai_evaluations_ignores_booleans_and_missing(self):
        evals = [
            {"relevance_score": 80.0, "communication_score": 90.0},
            {"relevance_score": True, "communication_score": 70.0},
            {"relevance_score": None, "communication_score": 80.0},
        ]
        features, notes, used = from_ai_evaluations(evals)
        self.assertAlmostEqual(features["interview_answer_relevance"], 0.80)
        self.assertAlmostEqual(features["communication_assessment"], 0.90)
        self.assertEqual(used, 1)
        self.assertTrue(any("Skipped 2" in n for n in notes))

    def test_from_ai_evaluations_expected_count_not_met(self):
        evals = [{"relevance_score": 85.0, "communication_score": 90.0}]
        features, notes, used = from_ai_evaluations(evals, expected_count=3)
        self.assertIsNone(features["interview_answer_relevance"])
        self.assertIsNone(features["communication_assessment"])
        self.assertEqual(used, 1)
        self.assertIn("interview not fully evaluated", notes)

    def test_from_ai_evaluations_empty_list(self):
        features, notes, used = from_ai_evaluations([])
        self.assertIsNone(features["interview_answer_relevance"])
        self.assertIsNone(features["communication_assessment"])
        self.assertEqual(used, 0)
        self.assertEqual(notes, [])


if __name__ == "__main__":
    unittest.main()
