"""Unit tests for external_validation ID reproduction and metric functions."""

import unittest
from pathlib import Path

from id_utils import clean_text, make_id
from metrics import accuracy, cohens_kappa, roc_auc, spearman_rank_corr


class TestMetrics(unittest.TestCase):
    def test_spearman_perfect_and_inverse(self):
        self.assertAlmostEqual(spearman_rank_corr([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertAlmostEqual(spearman_rank_corr([1, 2, 3, 4], [40, 30, 20, 10]), -1.0)

    def test_roc_auc(self):
        self.assertAlmostEqual(roc_auc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]), 1.0)
        self.assertAlmostEqual(roc_auc([0, 1, 0, 1], [0.5, 0.5, 0.5, 0.5]), 0.5)

    def test_accuracy_and_kappa(self):
        y1 = [0, 1, 2, 0, 1, 2]
        y2 = [0, 1, 2, 0, 1, 2]
        self.assertAlmostEqual(accuracy(y1, y2), 1.0)
        self.assertAlmostEqual(cohens_kappa(y1, y2, weights=None), 1.0)
        self.assertAlmostEqual(cohens_kappa(y1, y2, weights="quadratic"), 1.0)


class TestIDReproduction(unittest.TestCase):
    def test_clean_and_make_id_format(self):
        cleaned = clean_text("Hello\u00a0  world \n ")
        self.assertEqual(cleaned, "Hello world")
        jid = make_id(cleaned, "J")
        self.assertTrue(jid.startswith("J"))
        self.assertEqual(len(jid), 11)

    def test_dataset_present_150_match(self):
        data_root = Path("C:/datasets/hireai")
        if not data_root.exists():
            self.skipTest("C:/datasets/hireai not present on disk; skipping dataset ID check.")
        from run_validation import rebuild_150_pairs

        df = rebuild_150_pairs()
        self.assertEqual(len(df), 150)


if __name__ == "__main__":
    unittest.main()
