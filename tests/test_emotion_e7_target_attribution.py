from __future__ import annotations

import unittest

from emotion_targeting import classify_emotion_target


class EmotionE7TargetAttributionTests(unittest.TestCase):
    def test_direct_bot_hurt_is_high_confidence_and_settleable(self) -> None:
        result = classify_emotion_target("你真是个没用的垃圾，闭嘴")
        self.assertEqual("bot", result["target"])
        self.assertGreaterEqual(result["confidence"], 0.9)
        self.assertTrue(result["auto_settle"])

    def test_self_third_party_quote_and_logs_never_target_bot(self) -> None:
        samples = {
            "我真是个没用的废物": "self",
            "我同事真是个废物，烦死了": "other",
            "他说“你就是个垃圾”，我该怎么办": "other",
            "ERROR: user said 你是垃圾\nTraceback: line 1": "none",
            "```json\n{\"message\": \"你是垃圾\"}\n```": "none",
        }
        for text, expected in samples.items():
            with self.subTest(text=text):
                result = classify_emotion_target(text)
                self.assertEqual(expected, result["target"])
                self.assertFalse(result["auto_settle"])

    def test_ambiguous_negative_fails_neutral(self) -> None:
        result = classify_emotion_target("真垃圾，烦死了")
        self.assertEqual("ambiguous", result["target"])
        self.assertLess(result["confidence"], 0.65)
        self.assertFalse(result["auto_settle"])


if __name__ == "__main__":
    unittest.main()
