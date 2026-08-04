from __future__ import annotations

import unittest

from emotion_diagnostics import build_emotion_trace_projection, emotion_trace_summary


class EmotionE9DiagnosticProjectionTests(unittest.TestCase):
    def user(self) -> dict:
        return {
            "current_interaction": {"expression_band": "hurt", "load": 42.0, "recovery_band": "recovering"},
            "emotion_event_ledger": [{
                "event_id": "e1",
                "trace_id": "trace-1",
                "revision": 1,
                "origin_kind": "interaction",
                "event_type": "hurt",
                "intensity": 80,
                "confidence": 0.9,
                "status": "observed",
                "source_rule": "direct_bot_target",
                "occurred_at": "2026-08-04T12:00:00+08:00",
                "actor_ref": {"kind": "user", "id": "raw-user-id", "role": "speaker"},
                "target_ref": {"kind": "bot", "id": "self", "role": "bot_self"},
                "raw_text": "PRIVATE CHAT",
            }],
        }

    def test_projection_requires_admin_and_redacts_source_ids_and_text(self) -> None:
        denied = build_emotion_trace_projection(self.user(), "trace-1", requester_context={"is_admin": False})
        self.assertEqual("forbidden", denied["state"])
        result = build_emotion_trace_projection(
            self.user(),
            "trace-1",
            daily_state={
                "energy": 61,
                "mood_bias": "低落",
                "conditions": [{
                    "id": "memory-afterglow-e1",
                    "kind": "memory_afterglow",
                    "trace_id": "trace-1",
                    "source_event_id": "e1",
                    "source_revision": 1,
                    "energy_delta": -4,
                    "start_ts": 1,
                    "end_ts": 2,
                    "half_life_seconds": 1800,
                }],
            },
            expression_decision={"contract": "companion_interaction_expression.v2", "expression_band": "hurt"},
            memory_result={"state": "degraded", "items": [], "error_code": "bridge_exception"},
            requester_context={"is_admin": True},
        )
        self.assertEqual("degraded", result["state"])
        self.assertEqual(1, len(result["events"]))
        self.assertEqual(1, len(result["afterglow"]))
        rendered = repr(result)
        self.assertNotIn("PRIVATE CHAT", rendered)
        self.assertNotIn("raw-user-id", rendered)
        self.assertEqual(12, len(result["events"][0]["actor"]["id_hash"]))

    def test_summary_keeps_latest_revision_per_trace(self) -> None:
        user = self.user()
        user["emotion_event_ledger"].append({**user["emotion_event_ledger"][0], "revision": 2, "status": "revised"})
        summary = emotion_trace_summary(user)
        self.assertEqual(1, len(summary))
        self.assertEqual(2, summary[0]["revision"])


if __name__ == "__main__":
    unittest.main()
