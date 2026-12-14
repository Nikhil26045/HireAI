"""
End-to-end validation tests for the candidate scoring chain.
"""

import sys
import unittest
from pathlib import Path
from typing import List

PROTOTYPE_DIR = Path(__file__).resolve().parent.parent
if str(PROTOTYPE_DIR) not in sys.path:
    sys.path.insert(0, str(PROTOTYPE_DIR))

from scoring_prototype import score_candidate
from validation.run_validation import score_sample_candidate
from validation.sample_candidates import SAMPLE_CANDIDATES

# Stated tolerance before running: ML Ridge model vs rule-based scorer
# should agree within 5.0 points on the 0-100 scale for complete candidates.
ML_VS_RULE_TOLERANCE = 5.0


def _spearman_rank_corr(x: List[float], y: List[float]) -> float:
    """Plain-Python Spearman rank correlation (no external dependencies)."""
    n = len(x)
    if n < 2 or n != len(y):
        return 0.0

    def _ranks(vals: List[float]) -> List[float]:
        indexed = sorted(enumerate(vals), key=lambda t: t[1])
        ranks = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and indexed[j + 1][1] == indexed[i][1]:
                j += 1
            avg_rank = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                ranks[indexed[k][0]] = avg_rank
            i = j + 1
        return ranks

    rx = _ranks(x)
    ry = _ranks(y)
    mean_x = sum(rx) / n
    mean_y = sum(ry) / n
    num = sum((a - mean_x) * (b - mean_y) for a, b in zip(rx, ry))
    den_x = sum((a - mean_x) ** 2 for a in rx) ** 0.5
    den_y = sum((b - mean_y) ** 2 for b in ry) ** 0.5
    if den_x == 0.0 or den_y == 0.0:
        return 0.0
    return num / (den_x * den_y)


class TestEndToEndValidation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.results = {}
        for cand in SAMPLE_CANDIDATES:
            req, resp, all_flags = score_sample_candidate(cand)
            cls.results[cand["candidate_id"]] = (cand, req, resp, all_flags)

    def test_a_all_candidates_return_response(self) -> None:
        self.assertEqual(len(self.results), len(SAMPLE_CANDIDATES))
        for cid, (_, _, resp, _) in self.results.items():
            self.assertEqual(resp.candidate_id, cid)

    def test_b_statuses_match_expected(self) -> None:
        for cid, (cand, _, resp, _) in self.results.items():
            self.assertEqual(
                resp.evaluation_status,
                cand["expected_status"],
                f"{cid}: expected {cand['expected_status']}, got {resp.evaluation_status}",
            )

    def test_c_group_means_and_spearman_rank(self) -> None:
        means = {}
        for grp in ("strong", "average", "weak"):
            scores = [
                resp.overall_candidate_score
                for cand, _, resp, _ in self.results.values()
                if cand["expected_group"] == grp
            ]
            self.assertTrue(all(s is not None for s in scores))
            means[grp] = sum(scores) / len(scores)

        self.assertGreater(means["strong"], means["average"])
        self.assertGreater(means["average"], means["weak"])

        ordered = [
            (cand["intended_rank"], resp.overall_candidate_score)
            for cand, _, resp, _ in self.results.values()
            if "intended_rank" in cand
        ]
        # Lower intended_rank (1 = best) should correspond to higher score,
        # so negate score to compare rank-to-rank.
        intended = [float(r) for r, _ in ordered]
        neg_scores = [-float(s) for _, s in ordered]
        rho = _spearman_rank_corr(intended, neg_scores)
        print(f"\n[Validation] Spearman rank correlation (strong/avg/weak): {rho:.4f}")
        self.assertGreaterEqual(rho, 0.90)

    def test_c2_within_group_order(self) -> None:
        for prefix in ("strong", "avg", "weak"):
            scores = [
                self.results[f"{prefix}_{i}"][2].overall_candidate_score
                for i in range(1, 5)
            ]
            self.assertEqual(
                scores,
                sorted(scores, reverse=True),
                f"Within-group order violated for {prefix}: {scores}",
            )
            self.assertEqual(len(set(scores)), 4, f"Expected strictly decreasing scores for {prefix}: {scores}")

    def test_d_fairness_pair_identical_and_flagged(self) -> None:
        _, _, resp_a, flags_a = self.results["fairness_a"]
        _, _, resp_b, flags_b = self.results["fairness_b"]

        self.assertEqual(resp_a.overall_candidate_score, resp_b.overall_candidate_score)
        self.assertEqual(resp_a.pre_interview_score, resp_b.pre_interview_score)
        self.assertEqual(resp_a.category_scores, resp_b.category_scores)

        for field in ("name", "gender", "college"):
            self.assertTrue(
                any(field in f.lower() for f in flags_a),
                f"Expected '{field}' in fairness_a flags: {flags_a}",
            )
            self.assertTrue(
                any(field in f.lower() for f in flags_b),
                f"Expected '{field}' in fairness_b flags: {flags_b}",
            )

    def test_e_incomplete_candidates_no_fake_final_score(self) -> None:
        for cid, (cand, _, resp, _) in self.results.items():
            if cand["expected_status"] != "COMPLETED":
                self.assertIsNone(
                    resp.overall_candidate_score,
                    f"{cid} is {resp.evaluation_status} but got overall_candidate_score={resp.overall_candidate_score}",
                )
                self.assertFalse(resp.is_complete)

    def test_f_garbage_input_clamped_or_flagged(self) -> None:
        _, req, resp, all_flags = self.results["garbage_1"]
        self.assertIsNotNone(resp)
        self.assertTrue(len(all_flags) > 0, "Expected flags for garbage_1")
        for val in (
            req.required_skills_matched,
            req.overall_jd_relevance,
            req.interview_answer_relevance,
            req.communication_assessment,
        ):
            if val is not None:
                self.assertGreaterEqual(val, 0.0)
                self.assertLessEqual(val, 1.0)

    def test_g_freshers_not_marked_incomplete(self) -> None:
        for cid in ("fresher_1", "fresher_2"):
            _, _, resp, _ = self.results[cid]
            self.assertEqual(resp.evaluation_status, "COMPLETED")
            self.assertTrue(resp.is_complete)
            self.assertIsNotNone(resp.overall_candidate_score)

    def test_h_ml_vs_rule_based_within_tolerance(self) -> None:
        max_diff = 0.0
        for cid, (cand, req, resp, _) in self.results.items():
            if resp.evaluation_status != "COMPLETED":
                continue
            rule_res = score_candidate(req.model_dump())
            rule_score = rule_res["overall_candidate_score"]
            diff = abs(resp.overall_candidate_score - rule_score)
            if diff > max_diff:
                max_diff = diff
        print(f"\n[Validation] Max |ML - Rule| difference: {max_diff:.4f} (tolerance {ML_VS_RULE_TOLERANCE})")
        self.assertLessEqual(max_diff, ML_VS_RULE_TOLERANCE)

    def test_i_deterministic_scoring(self) -> None:
        cand = SAMPLE_CANDIDATES[0]
        _, resp1, _ = score_sample_candidate(cand)
        _, resp2, _ = score_sample_candidate(cand)
        self.assertEqual(resp1.overall_candidate_score, resp2.overall_candidate_score)
        self.assertEqual(resp1.pre_interview_score, resp2.pre_interview_score)
        self.assertEqual(resp1.evaluation_status, resp2.evaluation_status)


if __name__ == "__main__":
    unittest.main()
