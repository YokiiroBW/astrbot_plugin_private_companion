from __future__ import annotations

import unittest

from companion_interaction_expression import current_interaction_projection
from interaction_dynamics import settle_interaction_dynamics
from relationship_policy import relationship_stage_for_score


class EmotionE5InteractionDynamicsTests(unittest.TestCase):
    def test_ninety_minute_boundary_has_no_ttl_cliff(self) -> None:
        state = settle_interaction_dynamics(
            {}, requested_band="hurt", event_kind="hurt", intensity=60, now=1000.0
        )
        at_89 = current_interaction_projection(state, now=1000.0 + 89 * 60)
        at_90 = current_interaction_projection(state, now=1000.0 + 90 * 60)
        self.assertEqual("hurt", at_89["expression_band"])
        self.assertEqual("hurt", at_90["expression_band"])
        self.assertLess(at_90["load"], at_89["load"])
        self.assertLess(at_89["load"] - at_90["load"], 1.0)

    def test_repeated_hurt_is_bounded_and_apology_recovers_gradually(self) -> None:
        state: dict = {}
        for offset in range(6):
            state = settle_interaction_dynamics(
                state, requested_band="avoidant", event_kind="hurt", intensity=95, now=1000.0 + offset
            )
        self.assertLessEqual(state["load"], 100.0)
        recovered = settle_interaction_dynamics(
            state, requested_band="warm", event_kind="apology", intensity=80, now=1010.0
        )
        self.assertLess(recovered["load"], state["load"])
        self.assertGreater(recovered["load"], 0.0)
        self.assertIn(recovered["expression_band"], {"hurt", "avoidant"})
        self.assertEqual("recovering", recovered["recovery_band"])

    def test_relationship_stage_uses_enter_and_exit_margins(self) -> None:
        self.assertEqual(
            "acquaintance",
            relationship_stage_for_score(205, previous_stage_key="acquaintance")["phase"]["key"],
        )
        self.assertEqual(
            "familiar",
            relationship_stage_for_score(220, previous_stage_key="acquaintance")["phase"]["key"],
        )
        self.assertEqual(
            "familiar",
            relationship_stage_for_score(195, previous_stage_key="familiar")["phase"]["key"],
        )
        self.assertEqual(
            "acquaintance",
            relationship_stage_for_score(179, previous_stage_key="familiar")["phase"]["key"],
        )


if __name__ == "__main__":
    unittest.main()
