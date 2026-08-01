from __future__ import annotations

import ast
import asyncio
import copy
from pathlib import Path
import re
import time
from types import SimpleNamespace
from typing import Any
import unittest


ROOT = Path(__file__).resolve().parents[1]


def _single_line(value: Any, limit: int = 1000) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def _safe_int(value: Any, default: int = 0, minimum: int | None = None) -> int:
    try:
        result = int(value)
    except (TypeError, ValueError):
        result = default
    return max(minimum, result) if minimum is not None else result


class _Logger:
    def warning(self, *_args: Any, **_kwargs: Any) -> None:
        return None


def _load_methods(filename: str, class_name: str, names: set[str]) -> dict[str, Any]:
    source = (ROOT / filename).read_text(encoding="utf-8")
    tree = ast.parse(source)
    owner = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name)
    namespace: dict[str, Any] = {
        "Any": Any,
        "_single_line": _single_line,
        "_safe_int": _safe_int,
        "_now_ts": lambda: 123.0,
        "logger": _Logger(),
        "time": time,
        "deepcopy": copy.deepcopy,
    }
    for node in owner.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in names:
            module = ast.Module(body=[copy.deepcopy(node)], type_ignores=[])
            ast.fix_missing_locations(module)
            exec(compile(module, str(ROOT / filename), "exec"), namespace)
    return {name: namespace[name] for name in names}


WORLDBOOK_METHODS = _load_methods(
    "worldbook.py",
    "WorldbookMixin",
    {
        "_ensure_worldbook_group_observation_profile",
        "_worldbook_group_observation_profile_by_identity",
    },
)
GROUP_METHODS = _load_methods(
    "group_observation.py",
    "GroupObservationMixin",
    {
        "_record_group_observation_profile_projection_result",
        "_update_group_observation",
        "_capture_group_observation_once",
        "_group_observation_marker_matches",
    },
)
PAGE_METHODS = _load_methods(
    "page_api_users_groups.py",
    "PrivateCompanionPageApiUsersGroupsMixin",
    {
        "_observation_profile_by_user_id_locked",
        "_observation_user_summary",
        "_observation_user_detail",
        "list_users",
    },
)
PAGE_API_METHODS = _load_methods(
    "page_api.py",
    "PrivateCompanionPageApi",
    {"_worldbook_member_profile_summary"},
)
CORE_STORE_METHODS = _load_methods(
    "core_store.py",
    "CoreStoreMixin",
    {"_merge_group_observation_into_private_user"},
)


class _GroupHost:
    enable_group_member_profiles = True
    enable_worldbook_member_recognition = False
    max_group_recent_messages = 12
    enable_group_slang_learning = False
    enable_group_topic_threads = False
    enable_group_relationship_graph = False
    enable_group_interjection_feedback = False

    def __init__(self) -> None:
        self.data: dict[str, Any] = {}
        self.allowed = True

    def _group_enabled_for_event(self, _group_id: str) -> bool:
        return self.allowed

    def _analyze_group_injection_guard(self, _text: str, *, sender_id: str = "") -> dict[str, Any]:
        return {"blocked": False, "score": 0, "reasons": []}

    def _group_name_from_event(self, _event: Any) -> str:
        return ""

    def _sender_qq_nickname(self, _event: Any) -> str:
        return "QQ昵称"

    def _worldbook_profile_by_user_id(self, _user_id: str, *, include_observation: bool = False) -> None:
        return None

    @staticmethod
    def _group_member_identity_name(_user_id: str, fallback: str = "", *, limit: int = 30) -> str:
        return _single_line(fallback, limit)

    def _record_user_recent_group_message_from_observation(self, **_kwargs: Any) -> None:
        return None

    def _remember_worldbook_observed_name(self, _user_id: str, _name: str) -> None:
        return None

    def _maybe_add_worldbook_pending_observation(self, **_kwargs: Any) -> None:
        return None

    @staticmethod
    def _expression_group_learning_source_enabled(_group_id: str) -> bool:
        return False

    def _update_group_atmosphere(self, _group: dict[str, Any]) -> None:
        return None

    def _ensure_group_relationship_user_profile(self, *, group_id: str, sender_id: str, qq_nickname: str = "", group_card: str = "", now: float | None = None) -> tuple[dict[str, Any], bool]:
        users = self.data.setdefault("users", {})
        created = sender_id not in users
        user = users.setdefault(
            sender_id,
            {
                "nickname": qq_nickname or group_card or sender_id,
                "enabled": False,
                "private_companion_enabled": False,
                "group_relationship_enabled": True,
                "private_memory_enabled": False,
                "cross_group_memory_enabled": False,
                "p4_eligible": False,
                "relationship_role": "friend",
                "relationship_mode": "normal",
                "relationship_score": 0,
                "group_observation_scope_ids": [],
            },
        )
        if group_id not in user["group_observation_scope_ids"]:
            user["group_observation_scope_ids"].append(group_id)
        user["last_group_observed_at"] = now or 123.0
        return user, created


for _name, _method in {**WORLDBOOK_METHODS, **GROUP_METHODS}.items():
    setattr(_GroupHost, _name, _method)


class _PagePlugin:
    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data
        self._data_lock = _AsyncLock()

    @staticmethod
    def _format_timestamp_elapsed(value: Any) -> str:
        return f"at:{value}" if value else ""

    def _worldbook_group_observation_profile_by_identity(self, user_id: str) -> tuple[str, dict[str, Any]] | None:
        profiles = self.data.get("worldbook_member_profiles", {})
        profile = profiles.get(user_id) if isinstance(profiles, dict) else None
        return (user_id, profile) if isinstance(profile, dict) and profile.get("observation_only") else None


class _PageHost:
    def __init__(self, data: dict[str, Any]) -> None:
        self.plugin = _PagePlugin(data)

    _single_line = staticmethod(_single_line)

    @staticmethod
    def _query_int(_name: str, default: int, _minimum: int, _maximum: int) -> int:
        return default

    @staticmethod
    def _ok(value: dict[str, Any]) -> dict[str, Any]:
        return value

    @staticmethod
    def _user_summary(user_id: str, user: dict[str, Any]) -> dict[str, Any]:
        return {
            "user_id": user_id,
            "display_name": user.get("nickname", user_id),
            "platform_group": "qq",
            "last_seen_ts": user.get("last_seen", user.get("last_group_observed_at", 0)),
            "observation_only": False,
            "group_observation_profile": bool(user.get("group_relationship_enabled")),
            "group_relationship_enabled": bool(user.get("group_relationship_enabled")),
            "private_companion_enabled": bool(user.get("enabled", False)),
            "proactive_contact_enabled": False,
            "private_memory_enabled": bool(user.get("private_memory_enabled", False)),
            "cross_group_memory_enabled": bool(user.get("cross_group_memory_enabled", False)),
            "p4_eligible": bool(user.get("p4_eligible", False)),
            "relationship_stage": "初识",
            "current_interaction": user.get("current_interaction", {}),
        }

    @staticmethod
    def _relationship_panel(_user_id: str, user: dict[str, Any], **_kwargs: Any) -> dict[str, Any]:
        return {"current_interaction": user.get("current_interaction", {}), "expression_decision": {}}

    @staticmethod
    def _normalize_important_memories(_value: Any) -> list[dict[str, Any]]:
        return []


for _name, _method in {**PAGE_METHODS, **PAGE_API_METHODS}.items():
    setattr(_PageHost, _name, _method)


class _PrivateMergeHost:
    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data


for _name, _method in {**WORLDBOOK_METHODS, **CORE_STORE_METHODS}.items():
    setattr(_PrivateMergeHost, _name, _method)


class _AsyncLock:
    async def __aenter__(self) -> "_AsyncLock":
        return self

    async def __aexit__(self, _exc_type: Any, _exc: Any, _tb: Any) -> None:
        return None


class GroupProfileProjectionTests(unittest.TestCase):
    def test_enabled_whitelisted_message_creates_one_cross_group_observation_profile(self) -> None:
        host = _GroupHost()
        group_a: dict[str, Any] = {}
        group_b: dict[str, Any] = {}

        host._update_group_observation(group_a, sender_id="10001", sender_name="甲群名片", text="你好", group_id="group-a")
        host._update_group_observation(group_b, sender_id="10001", sender_name="乙群名片", text="又见面了", group_id="group-b")

        profile = host.data["worldbook_member_profiles"]["10001"]
        self.assertTrue(profile["observation_only"])
        self.assertIn("10001", host.data["users"])
        self.assertTrue(host.data["users"]["10001"]["group_relationship_enabled"])
        self.assertFalse(host.data["users"]["10001"]["private_companion_enabled"])
        self.assertEqual({"group-a", "group-b"}, set(profile["group_observation_scope_ids"]))
        self.assertEqual(1, host.data["group_observation_profile_projection_stats"]["counts"]["created"])
        self.assertEqual(1, host.data["group_observation_profile_projection_stats"]["counts"]["updated"])

    def test_disabled_or_non_whitelisted_or_empty_messages_do_not_create_profiles(self) -> None:
        host = _GroupHost()
        host.enable_group_member_profiles = False
        host._update_group_observation({}, sender_id="10001", sender_name="名片", text="你好", group_id="group-a")
        self.assertNotIn("worldbook_member_profiles", host.data)
        self.assertEqual("skipped_member_profiles_disabled", host.data["group_observation_profile_projection_stats"]["last_result_code"])

        host = _GroupHost()
        host.allowed = False
        host._update_group_observation({}, sender_id="10001", sender_name="名片", text="你好", group_id="not-allowed")
        self.assertNotIn("worldbook_member_profiles", host.data)
        self.assertEqual("skipped_group_not_allowed", host.data["group_observation_profile_projection_stats"]["last_result_code"])

        host = _GroupHost()
        self.assertFalse(host._capture_group_observation_once({}, sender_id="10001", sender_name="名片", text="", group_id="group-a"))
        self.assertNotIn("worldbook_member_profiles", host.data)
        self.assertEqual("skipped_empty_message", host.data["group_observation_profile_projection_stats"]["last_result_code"])

    def test_projection_failure_is_recorded_but_does_not_block_group_observation(self) -> None:
        host = _GroupHost()
        host._ensure_worldbook_group_observation_profile = lambda **_kwargs: (_ for _ in ()).throw(RuntimeError("test"))
        group: dict[str, Any] = {}

        host._update_group_observation(group, sender_id="10001", sender_name="名片", text="仍然观察", group_id="group-a")

        self.assertEqual("failed", host.data["group_observation_profile_projection_stats"]["last_result_code"])
        self.assertEqual(1, len(group["recent_messages"]))

    def test_user_page_dto_is_full_group_relationship_profile_without_private_capabilities(self) -> None:
        data = {
            "worldbook_member_profiles": {
                "10001": {
                    "user_id": "10001",
                    "name": "QQ昵称",
                    "observation_only": True,
                    "profile_origin": "group_observation",
                    "group_observation_scope_ids": ["group-a", "group-b", "group-a"],
                    "last_observed_at": 123.0,
                    "proactive_contact_enabled": True,
                    "private_memory_enabled": True,
                    "cross_group_memory_enabled": True,
                    "p4_eligible": True,
                }
            }
        }
        host = _PageHost(data)
        found = host._observation_profile_by_user_id_locked(data, "10001")
        self.assertIsNotNone(found)
        profile_id, profile = found or ("", {})
        detail = host._observation_user_detail(profile_id, profile)

        self.assertEqual("qq", detail["platform_group"])
        self.assertEqual("group_observation", detail["profile_source"])
        self.assertFalse(detail["observation_only"])
        self.assertTrue(detail["group_observation_profile"])
        self.assertTrue(detail["group_relationship_enabled"])
        self.assertEqual(2, detail["observed_group_count"])
        self.assertFalse(detail["proactive_contact_enabled"])
        self.assertFalse(detail["private_memory_enabled"])
        self.assertFalse(detail["cross_group_memory_enabled"])
        self.assertFalse(detail["p4_eligible"])
        self.assertEqual({}, detail["memory"])
        self.assertEqual([], detail["worldbook_member"]["important_memories"])
        self.assertFalse(detail["worldbook_member"]["proactive_contact_enabled"])

    def test_user_list_includes_observation_projection_without_creating_a_private_user(self) -> None:
        data = {
            "users": {"20002": {"nickname": "私聊用户", "last_seen": 80}},
            "worldbook_member_profiles": {
                "10001": {
                    "user_id": "10001",
                    "name": "群聊对象",
                    "observation_only": True,
                    "group_observation_scope_ids": ["group-a"],
                    "last_observed_at": 120,
                },
                "20002": {
                    "user_id": "20002",
                    "name": "应被私聊档案遮蔽",
                    "observation_only": True,
                },
            },
        }
        result = asyncio.run(_PageHost(data).list_users())

        self.assertEqual(2, result["total"])
        self.assertEqual(1, result["private_total"])
        self.assertEqual(1, result["observation_total"])
        observed = next(item for item in result["items"] if item["user_id"] == "10001")
        self.assertFalse(observed["observation_only"])
        self.assertTrue(observed["group_observation_profile"])
        self.assertEqual("group_observation", observed["profile_source"])
        self.assertEqual({"20002"}, set(data["users"]))

    def test_first_real_private_profile_merges_exact_observation_metadata_without_group_content(self) -> None:
        data = {
            "worldbook_member_profiles": {
                "10001": {
                    "user_id": "10001",
                    "name": "QQ nickname",
                    "observation_only": True,
                    "group_observation_scope_ids": ["group-a", "group-b"],
                    "group_aliases": {"group-a": ["group card"]},
                    "content": "group-only description",
                    "important_memories": ["must not merge"],
                }
            }
        }
        host = _PrivateMergeHost(data)
        private_user: dict[str, Any] = {"nickname": "default", "companion_memory": {}}

        changed = host._merge_group_observation_into_private_user(
            "10001",
            private_user,
            now=456.0,
            use_observed_name=True,
        )
        repeated = host._merge_group_observation_into_private_user(
            "10001",
            private_user,
            now=789.0,
            use_observed_name=True,
        )

        self.assertTrue(changed)
        self.assertFalse(repeated)
        self.assertEqual("QQ nickname", private_user["nickname"])
        self.assertEqual(["group-a", "group-b"], private_user["group_observation_scope_ids"])
        self.assertEqual({"group-a": ["group card"]}, private_user["group_observation_aliases"])
        self.assertEqual({}, private_user["companion_memory"])
        self.assertNotIn("content", private_user)
        self.assertNotIn("important_memories", private_user)
        observation = data["worldbook_member_profiles"]["10001"]
        self.assertTrue(observation["private_profile_merged"])
        self.assertEqual("10001", observation["private_user_id"])


if __name__ == "__main__":
    unittest.main()
