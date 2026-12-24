"""Unit tests for BERT chunking and paired bootstrap difference."""

import unittest

from chunking_bert import chunk_words
from metrics_bert import paired_bootstrap_spearman_diff, rank_average


class TestChunkingBert(unittest.TestCase):
    def test_short_text_single_chunk(self):
        chunks = chunk_words("one two three", chunk_size=200, overlap=40)
        self.assertEqual(chunks, ["one two three"])

    def test_overlap_and_stride(self):
        words = [f"w{i}" for i in range(250)]
        chunks = chunk_words(" ".join(words), chunk_size=200, overlap=40)
        self.assertEqual(len(chunks), 2)
        self.assertEqual(len(chunks[0].split()), 200)
        # Second chunk starts at 200 - 40 = 160, so 90 words remain
        self.assertEqual(len(chunks[1].split()), 90)
        self.assertEqual(chunks[1].split()[0], "w160")


class TestPairedBootstrapBert(unittest.TestCase):
    def test_paired_bootstrap_positive_diff(self):
        y = [0, 0, 1, 1, 2, 2, 0, 1, 2, 0]
        s_new = [0.1, 0.2, 0.5, 0.6, 0.9, 0.95, 0.15, 0.55, 0.85, 0.05]
        s_base = [0.9, 0.8, 0.5, 0.4, 0.1, 0.05, 0.85, 0.45, 0.15, 0.95]
        diff, (lo, hi) = paired_bootstrap_spearman_diff(s_new, s_base, y, n_boot=500, seed=42)
        self.assertGreater(diff, 1.5)
        self.assertGreater(lo, 0.0)
        self.assertLessEqual(lo, hi)

    def test_rank_average_range(self):
        ra = rank_average([10, 20, 30], [1, 2, 3])
        self.assertEqual(len(ra), 3)
        self.assertTrue(all(0.0 <= v <= 1.0 for v in ra))


if __name__ == "__main__":
    unittest.main()
