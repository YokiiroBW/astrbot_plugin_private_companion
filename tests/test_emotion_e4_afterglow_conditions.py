from __future__ import annotations

import ast
import asyncio
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from types import SimpleNamespace
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

if "astrbot.api" not in sys.modules:
    astrbot = types.ModuleType("astrbot")
    api = types.ModuleType("astrbot.api")
    api.logger = SimpleNamespace(debug=lambda *args, **kwargs: None, warning=lambda *args, **kwargs: None)
    sys.modules["astrbot"] = astrbot
    sys.modules["astrbot.api"] = api


def load_adapter():
    package_name = "emotion_e4_companion"
    package = types.ModuleType(package_name)
    package.__path__ = [str(ROOT)]
    sys.modules[package_name] = package
    spec = importlib.util.spec_from_file_location(
        f"{package_name}.memory_companion_adapter", ROOT / "memory_companion_adapter.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.MemoryCompanionAdapterMixin


MemoryCompanionAdapterMixin = load_adapter()


class Bridge:
    def __init__(self) -> None:
        self.acked: list[dict[str, Any]] = []

    async def list_emotion_events(self, **_kwargs: Any) -> dict[str, Any]:
        event = {
            "event_id": "emo-a",
            "revision": 1,
            "trace_id": "trace-a",
            "session_id": "session-a",
            "event_type": "warm_memory",
            "energy_delta": 4.0,
            "intensity": 80,
            "valence": 0.5,
            "arousal": 0.3,
            "vulnerability": 0.2,
            "confidence": 0.9,
        }
        return {"events": [event, dict(event)]}

    async def ack_emotion_events(self, refs: list[dict[str, Any]], **_kwargs: Any) -> dict[str, Any]:
        self.acked.extend(refs)
        return {"acked": len(refs)}


class Host(MemoryCompanionAdapterMixin):
    enable_memory_companion_emotional_drift = True
    enable_memory_companion_cross_window_emotion = True

    def __init__(self, bridge: Bridge) -> None:
        self.bridge = bridge
        self.data = {"state_conditions": [], "daily_weather": {}}
        self.saved = 0

    def _memory_companion_bridge(self):
        return self.bridge

    def _compose_state_from_conditions(self, _weather: dict[str, Any]) -> dict[str, Any]:
        return {"energy": 79, "conditions": list(self.data["state_conditions"])}

    def _save_data_sync(self) -> None:
        self.saved += 1


class EmotionE4AfterglowConditionTests(unittest.TestCase):
    def test_afterglow_upserts_by_event_id_and_acks_after_save(self) -> None:
        bridge = Bridge()
        host = Host(bridge)
        asyncio.run(host._memory_companion_apply_emotional_drift(session_id="session-a"))
        self.assertEqual(1, host.saved)
        self.assertEqual(1, len(host.data["state_conditions"]))
        condition = host.data["state_conditions"][0]
        self.assertEqual("memory_afterglow", condition["kind"])
        self.assertEqual("emo-a", condition["source_event_id"])
        self.assertEqual(1800.0, condition["half_life_seconds"])
        self.assertEqual([{"event_id": "emo-a", "revision": 1}], bridge.acked)

    def test_afterglow_decay_is_monotonic(self) -> None:
        source = (ROOT / "daily_state.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        owner = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "DailyStateMixin")
        methods = {
            node.name: node
            for node in owner.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name in {"_memory_afterglow_decay", "_condition_effective_energy_delta"}
        }
        module = ast.Module(body=list(methods.values()), type_ignores=[])
        ast.fix_missing_locations(module)
        namespace = {"Any": Any, "_safe_float": lambda value, default=0.0: float(value or default), "_safe_int": lambda value, default=0, *_args: int(float(value or default))}
        exec(compile(module, str(ROOT / "daily_state.py"), "exec"), namespace)
        host = SimpleNamespace()
        host._memory_afterglow_decay = lambda cond, now: namespace["_memory_afterglow_decay"](cond, now=now)
        condition = {"kind": "memory_afterglow", "energy_delta": -8, "start_ts": 1000.0, "half_life_seconds": 100.0}
        values = [namespace["_condition_effective_energy_delta"](host, condition, now=at) for at in (1000.0, 1100.0, 1200.0)]
        self.assertEqual([-8, -4, -2], values)


if __name__ == "__main__":
    unittest.main()
