import unittest
from feature_adapter import (
    build_score_request,
    from_ai_evaluations,
    from_match_result,
    from_parsed_resume,
)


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

    def test_from_parsed_resume_normal(self):
        parsed_data = {
            "skills": ["Python", "FastAPI", "PostgreSQL"],
            "total_experience_years": 3,
            "education": [
                {
                    "level": "Graduation",
                    "degree": "B.Tech",
                    "institution": "ABC Institute of Technology",
                    "year": "2022",
                    "score": "8.5 CGPA",
                }
            ],
            "experience": [
                {
                    "company": "Acme Corp",
                    "location": "Remote",
                    "role": "Backend Engineer",
                    "start_date": "Jan 2022",
                    "end_date": "Present",
                    "description": ["Built FastAPI services"],
                }
            ],
        }
        job = {
            "experience_min": 2,
            "education_requirement": "Bachelor's or Master's in CS",
        }
        requirements = [
            {"requirement_type": "skill", "requirement_name": "python", "importance": 5},
            {"requirement_type": "skill", "requirement_name": "FastAPI", "importance": 3},
            {"requirement_type": "skill", "requirement_name": "Docker", "importance": 2},
            {"requirement_type": "experience", "requirement_name": "2+ years", "importance": 4},
        ]
        features, notes = from_parsed_resume(parsed_data, job, requirements)
        self.assertAlmostEqual(features["skills_relevance"], 0.8)
        self.assertAlmostEqual(features["relevant_experience"], 1.0)
        self.assertAlmostEqual(features["education_relevance"], 1.0)
        self.assertEqual(notes, [])

    def test_from_parsed_resume_fresher_and_empty_skills(self):
        parsed_data = {
            "skills": [],
            "total_experience_years": None,
            "education": [{"raw": "B.Tech in Computer Science, 2025"}],
        }
        job = {"experience_min": 2, "education_requirement": "B.Tech"}
        requirements = [
            {"requirement_type": "skill", "requirement_name": "Python", "importance": 5},
        ]
        features, notes = from_parsed_resume(parsed_data, job, requirements)
        self.assertAlmostEqual(features["skills_relevance"], 0.0)
        self.assertAlmostEqual(features["relevant_experience"], 0.0)
        self.assertAlmostEqual(features["education_relevance"], 1.0)
        self.assertIn("no experience found, treated as 0", notes)
        self.assertIn("no skills found in parsed resume, treated as 0.0", notes)

    def test_from_parsed_resume_zero_exp_min_and_below_edu(self):
        parsed_data = {
            "skills": ["Python"],
            "total_experience_years": 0,
            "education": [{"level": "Diploma", "degree": "Diploma in CS"}],
        }
        job = {"experience_min": 0, "education_requirement": "Bachelor's in Management"}
        requirements = [
            {"requirement_type": "skill", "requirement_name": "Python", "importance": 4},
        ]
        features, notes = from_parsed_resume(parsed_data, job, requirements)
        self.assertAlmostEqual(features["relevant_experience"], 1.0)
        # Diploma (2) / Bachelor (3) = 0.6667
        self.assertAlmostEqual(features["education_relevance"], 2.0 / 3.0)
        self.assertEqual(notes, [])

    def test_from_parsed_resume_missing_data(self):
        features, notes = from_parsed_resume(None, {"experience_min": 2}, [])
        self.assertIsNone(features["skills_relevance"])
        self.assertIsNone(features["relevant_experience"])
        self.assertIsNone(features["education_relevance"])
        self.assertIn("parsed resume missing", notes)

    def test_from_parsed_resume_education_whole_word_matching(self):
        # "be" in "Cambridge" and "ma" in "Management" must not match B.E. or Master's.
        parsed_data = {
            "skills": ["Python"],
            "total_experience_years": 1,
            "education": [{"raw": "Cambridge Management Certificate"}],
        }
        job = {"experience_min": 1, "education_requirement": "Bachelor's"}
        features, notes = from_parsed_resume(parsed_data, job, [])
        self.assertIsNone(features["education_relevance"])
        self.assertIn("education not recognized in parsed resume", notes)
        self.assertIn("job has no skill requirements; add requirements to enable scoring", notes)

    def test_from_parsed_resume_education_order_of_checks(self):
        # "M.Tech" and "Post Graduation" -> master (4); "Graduation" -> bachelor (3).
        # If candidate has "Graduation" (3) and job requires "M.Tech" (4) -> 3/4 = 0.75.
        # If candidate has "Post Graduation" (4) and job requires "M.Tech" (4) -> 1.0.
        job = {"experience_min": 1, "education_requirement": "M.Tech"}
        grad_only = {
            "skills": ["Python"],
            "total_experience_years": 1,
            "education": [{"level": "Graduation", "degree": "B.Sc"}],
        }
        feats_grad, _ = from_parsed_resume(grad_only, job, [])
        self.assertAlmostEqual(feats_grad["education_relevance"], 0.75)

        postgrad = {
            "skills": ["Python"],
            "total_experience_years": 1,
            "education": [{"level": "Post Graduation"}],
        }
        feats_pg, _ = from_parsed_resume(postgrad, job, [])
        self.assertAlmostEqual(feats_pg["education_relevance"], 1.0)

    def test_from_parsed_resume_education_lowest_required_and_highest_candidate(self):
        # Job requires "Bachelor's or Master's" -> lowest is Bachelor (3).
        # Candidate has 10th (1) and M.Tech (4) -> highest is M.Tech (4) >= 3 -> 1.0.
        parsed_data = {
            "skills": ["Python"],
            "total_experience_years": 1,
            "education": [
                {"level": "10th", "degree": "CBSE(X)"},
                {"level": "Post Graduation", "degree": "M.Tech"},
            ],
        }
        job = {
            "experience_min": 1,
            "education_requirement": "Bachelor's or Master's",
        }
        features, _ = from_parsed_resume(parsed_data, job, [])
        self.assertAlmostEqual(features["education_relevance"], 1.0)

    def test_from_parsed_resume_rejects_booleans_and_reports_none_notes(self):
        parsed_data = {
            "total_experience_years": True,
            "education": [],
        }
        job = {"experience_min": False}
        requirements = [
            {"requirement_type": "skill", "requirement_name": "Python", "importance": True},
        ]
        features, notes = from_parsed_resume(parsed_data, job, requirements)
        self.assertIsNone(features["skills_relevance"])
        self.assertAlmostEqual(features["relevant_experience"], 1.0)
        self.assertAlmostEqual(features["education_relevance"], 1.0)
        self.assertIn("skills missing in parsed resume", notes)
        self.assertIn("job does not specify minimum experience; treated as satisfied", notes)
        self.assertIn("job has no education requirement; treated as satisfied", notes)

    def test_from_parsed_resume_invalid_candidate_experience_stays_none(self):
        parsed_data = {
            "skills": ["Python"],
            "total_experience_years": True,
            "education": [{"level": "Graduation", "degree": "B.Tech"}],
        }
        job = {"experience_min": 2, "education_requirement": "Bachelor's"}
        requirements = [
            {"requirement_type": "skill", "requirement_name": "Python", "importance": 5},
        ]
        features, notes = from_parsed_resume(parsed_data, job, requirements)
        self.assertIsNone(features["relevant_experience"])
        self.assertIn("invalid experience years in parsed resume", notes)

    def test_from_parsed_resume_job_missing_experience_min_treated_as_satisfied(self):
        parsed_data = {"skills": ["Python"], "total_experience_years": 1, "education": []}
        job = {"experience_min": None, "education_requirement": "Bachelor's"}
        features, notes = from_parsed_resume(parsed_data, job, [])
        self.assertAlmostEqual(features["relevant_experience"], 1.0)
        self.assertIn(
            "job does not specify minimum experience; treated as satisfied", notes
        )

    def test_from_parsed_resume_job_missing_education_requirement_treated_as_satisfied(self):
        parsed_data = {"skills": ["Python"], "total_experience_years": 1, "education": []}
        job = {"experience_min": 1, "education_requirement": None}
        features, notes = from_parsed_resume(parsed_data, job, [])
        self.assertAlmostEqual(features["education_relevance"], 1.0)
        self.assertIn(
            "job has no education requirement; treated as satisfied", notes
        )

    def test_from_parsed_resume_job_no_skill_requirements_stays_none(self):
        parsed_data = {"skills": ["Python"], "total_experience_years": 1, "education": []}
        job = {"experience_min": 1, "education_requirement": "Bachelor's"}
        requirements = [
            {"requirement_type": "experience", "requirement_name": "1+ years", "importance": 3}
        ]
        features, notes = from_parsed_resume(parsed_data, job, requirements)
        self.assertIsNone(features["skills_relevance"])
        self.assertIn(
            "job has no skill requirements; add requirements to enable scoring", notes
        )

    def test_build_score_request_combines_all_parts(self):
        resume_part = (
            {"skills_relevance": 0.8, "relevant_experience": 0.0, "education_relevance": 1.0},
            ["no experience found, treated as 0"],
        )
        match_part = (
            {
                "required_skills_matched": 0.75,
                "missing_required_skills": 0.0,
                "overall_jd_relevance": 0.75,
            },
            ["no critical requirements"],
        )
        interview_part = (
            {"interview_answer_relevance": 0.85, "communication_assessment": 0.9},
            [],
            2,
        )
        req, flags = build_score_request(
            "cand-123", resume_part, match_part, interview_part
        )
        self.assertEqual(req.candidate_id, "cand-123")
        self.assertAlmostEqual(req.skills_relevance, 0.8)
        self.assertAlmostEqual(req.relevant_experience, 0.0)
        self.assertAlmostEqual(req.education_relevance, 1.0)
        self.assertAlmostEqual(req.required_skills_matched, 0.75)
        self.assertAlmostEqual(req.missing_required_skills, 0.0)
        self.assertAlmostEqual(req.overall_jd_relevance, 0.75)
        self.assertAlmostEqual(req.interview_answer_relevance, 0.85)
        self.assertAlmostEqual(req.communication_assessment, 0.9)
        self.assertEqual(
            flags,
            ["no experience found, treated as 0", "no critical requirements"],
        )


if __name__ == "__main__":
    unittest.main()
