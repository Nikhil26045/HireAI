#!/usr/bin/env python3
"""
HireAI - FastAPI TestClient Suite for Candidate Scoring API
===========================================================
Author: Member 3 (Candidate Scoring Model & Recruiter Frontend)
Project: HireAI - AI-Based Candidate Evaluation System
"""

import re
import unittest
from fastapi.testclient import TestClient
from run_score_api_demo import app


FORBIDDEN_SUMMARY_WORDS = ("hire", "reject", "recommend", "select", "fail")


class TestCandidateScoringAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def _assert_neutral_summary(self, summary: str):
        lower = summary.lower()
        for word in FORBIDDEN_SUMMARY_WORDS:
            self.assertIsNone(
                re.search(rf"\b{word}\b", lower),
                f"Forbidden decision word '{word}' found in human_summary: {summary}",
            )

    def test_health_endpoint(self):
        resp = self.client.get("/api/v1/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ok")

    def test_model_info_endpoint(self):
        resp = self.client.get("/api/v1/score/model-info")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("model_version", data)
        self.assertIn("scikit_learn_version", data)
        self.assertIn("feature_order", data)
        self.assertEqual(len(data["feature_order"]), 8)
        self.assertIn("model_performance", data)

    def test_complete_candidate(self):
        payload = {
            "candidate_id": "API_COMPLETE_01",
            "skills_relevance": 0.85,
            "relevant_experience": 0.75,
            "education_relevance": 0.90,
            "required_skills_matched": 0.80,
            "missing_required_skills": 0.20,
            "overall_jd_relevance": 0.82,
            "interview_answer_relevance": 0.78,
            "communication_assessment": 0.85,
        }
        resp = self.client.post("/api/v1/score", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["evaluation_status"], "COMPLETED")
        self.assertTrue(data["is_complete"])
        self.assertEqual(data["scoring_engine"], "ml-ridge")
        self.assertIsNotNone(data["overall_candidate_score"])
        self.assertIsNone(data["pre_interview_score"])
        self.assertIsNotNone(data["feature_contributions"])
        self._assert_neutral_summary(data["human_summary"])

    def test_interview_pending_candidate(self):
        payload = {
            "candidate_id": "API_PENDING_02",
            "skills_relevance": 0.85,
            "relevant_experience": 0.75,
            "education_relevance": 0.90,
            "required_skills_matched": 0.80,
            "missing_required_skills": 0.20,
            "overall_jd_relevance": 0.82,
        }
        resp = self.client.post("/api/v1/score", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["evaluation_status"], "INTERVIEW_PENDING")
        self.assertFalse(data["is_complete"])
        self.assertIsNone(data["overall_candidate_score"])
        self.assertIsNotNone(data["pre_interview_score"])
        self.assertIsNone(data["category_scores"]["interview"])
        self._assert_neutral_summary(data["human_summary"])

    def test_partial_candidate(self):
        payload = {
            "candidate_id": "API_PARTIAL_03",
            "skills_relevance": 0.85,
            "required_skills_matched": 0.80,
            "missing_required_skills": 0.20,
            "overall_jd_relevance": 0.82,
        }
        resp = self.client.post("/api/v1/score", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["evaluation_status"], "PARTIAL")
        self.assertFalse(data["is_complete"])
        self.assertIsNone(data["overall_candidate_score"])
        self._assert_neutral_summary(data["human_summary"])

    def test_incomplete_candidate_returns_200(self):
        payload = {"candidate_id": "API_INCOMPLETE_04"}
        resp = self.client.post("/api/v1/score", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["evaluation_status"], "INCOMPLETE")
        self.assertFalse(data["is_complete"])
        self.assertIsNone(data["overall_candidate_score"])
        self._assert_neutral_summary(data["human_summary"])

    def test_contradictory_inputs_flagged(self):
        payload = {
            "candidate_id": "API_CONTRA_05",
            "skills_relevance": 0.85,
            "relevant_experience": 0.75,
            "education_relevance": 0.90,
            "required_skills_matched": 0.95,
            "missing_required_skills": 0.90,
            "overall_jd_relevance": 0.82,
            "interview_answer_relevance": 0.78,
            "communication_assessment": 0.85,
        }
        resp = self.client.post("/api/v1/score", json=payload)
        self.assertEqual(resp.status_code, 200)
        flags_text = " ".join(resp.json()["flags"]).lower()
        self.assertIn("contradictory", flags_text)

    def test_protected_fields_accepted_and_ignored(self):
        base_payload = {
            "candidate_id": "API_DEMO_06",
            "skills_relevance": 0.85,
            "relevant_experience": 0.75,
            "education_relevance": 0.90,
            "required_skills_matched": 0.80,
            "missing_required_skills": 0.20,
            "overall_jd_relevance": 0.82,
            "interview_answer_relevance": 0.78,
            "communication_assessment": 0.85,
        }
        demo_payload = dict(base_payload)
        demo_payload.update({
            "name": "Jane Doe",
            "gender": "Female",
            "college": "SKIT Jaipur",
            "photo": "https://example.com/photo.jpg",
            "age": 22,
        })

        base_resp = self.client.post("/api/v1/score", json=base_payload).json()
        demo_resp = self.client.post("/api/v1/score", json=demo_payload).json()

        self.assertEqual(base_resp["overall_candidate_score"], demo_resp["overall_candidate_score"])
        flags_text = " ".join(demo_resp["flags"]).lower()
        for field in ("gender", "college", "photo", "age"):
            self.assertIn(field, flags_text)

    def test_batch_scoring_and_limit(self):
        item = {"candidate_id": "BATCH_1", "skills_relevance": 0.8}
        resp = self.client.post("/api/v1/score/batch", json={"candidates": [item, item]})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()), 2)

        too_many = [item] * 101
        resp_over = self.client.post("/api/v1/score/batch", json={"candidates": too_many})
        self.assertEqual(resp_over.status_code, 422)

    def test_invalid_values_return_422(self):
        invalid_payloads = [
            {"candidate_id": "BAD_1", "skills_relevance": 1.5},
            {"candidate_id": "BAD_2", "skills_relevance": -0.2},
            {"candidate_id": "BAD_3", "skills_relevance": "abc"},
            {"candidate_id": "BAD_4", "skills_relevance": True},
            {"candidate_id": "BAD_5", "unknown_field": 0.5},
        ]
        for payload in invalid_payloads:
            resp = self.client.post("/api/v1/score", json=payload)
            self.assertEqual(resp.status_code, 422, f"Expected 422 for {payload}")


if __name__ == "__main__":
    unittest.main()
