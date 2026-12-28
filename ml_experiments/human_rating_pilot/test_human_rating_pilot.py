"""Unit tests for human_rating_pilot."""

import json
import unittest
from collections import Counter
from pathlib import Path

from sanitize import PROTECTED_KEYS, sanitize_resume_dict, sanitize_text


class TestSanitizer(unittest.TestCase):
    def test_strips_pii_and_protected_keys(self):
        raw = {
            "name": "Alice",
            "email": "alice@example.com",
            "phone": "555-123-4567",
            "gender": "Female",
            "role": "Backend Engineer",
            "summary": "Reach me at alice@example.com or 555-123-4567. Age: 28.",
        }
        cleaned = sanitize_resume_dict(raw)
        for k in PROTECTED_KEYS:
            self.assertNotIn(k, cleaned)
        self.assertNotIn("alice@example.com", cleaned["summary"])
        self.assertNotIn("555-123-4567", cleaned["summary"])
        self.assertNotIn("28", cleaned["summary"])

    def test_preserves_technical_words(self):
        text = "Built services in Go, Java, R, C++, and Python. Worked on schema, shell, and High School mentoring."
        cleaned = sanitize_text(text)
        for term in ["Go", "Java", "R", "C++", "Python", "schema", "shell", "High School"]:
            self.assertIn(term, cleaned)


class TestGeneratedCards(unittest.TestCase):
    def test_stratification_and_blind_cards(self):
        cards_path = Path("C:/datasets/hireai/human_rating_pilot/cards.json")
        key_path = Path("C:/datasets/hireai/human_rating_pilot/answer_key.json")
        if not cards_path.exists() or not key_path.exists():
            self.skipTest("Generated cards not found in C:/datasets/hireai/human_rating_pilot/")

        with open(cards_path, encoding="utf-8") as f:
            cards = json.load(f)
        with open(key_path, encoding="utf-8") as f:
            keys = json.load(f)

        self.assertEqual(len(cards), 60)
        self.assertEqual(len(keys), 60)

        band_counts = Counter(k["overlap_band"] for k in keys)
        self.assertEqual(band_counts["high"], 20)
        self.assertEqual(band_counts["medium"], 20)
        self.assertEqual(band_counts["low"], 20)

        forbidden_card_keys = {"job_id", "resume_id", "overlap_band", "overlap_ratio", "answer_levels"}
        for c in cards:
            self.assertTrue(forbidden_card_keys.isdisjoint(c.keys()))
            for qa in c["interview"]:
                self.assertNotIn("level", qa)
                self.assertNotIn("answer_level", qa)

    def test_card_id_not_correlated_with_overlap_band(self):
        key_path = Path("C:/datasets/hireai/human_rating_pilot/answer_key.json")
        if not key_path.exists():
            self.skipTest("answer_key.json not found")
        with open(key_path, encoding="utf-8") as f:
            keys = json.load(f)
        band_map = {"low": 0, "medium": 1, "high": 2}
        xs = list(range(len(keys)))
        ys = [band_map[k["overlap_band"]] for k in keys]
        mean_x = sum(xs) / len(xs)
        mean_y = sum(ys) / len(ys)
        num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
        den = (sum((x - mean_x) ** 2 for x in xs) * sum((y - mean_y) ** 2 for y in ys)) ** 0.5
        corr = num / den
        self.assertLess(abs(corr), 0.25)


if __name__ == "__main__":
    unittest.main()
