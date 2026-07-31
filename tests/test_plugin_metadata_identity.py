from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_chat_side_display_name_preserves_stable_plugin_identity():
    metadata = (ROOT / "metadata.yaml").read_text(encoding="utf-8")
    identity = (ROOT / "plugin_identity.py").read_text(encoding="utf-8")

    assert "name: astrbot_plugin_private_companion" in metadata
    assert "display_name: 雪色的陪伴插件-聊天侧" in metadata
    assert 'version: 5.10.7' in metadata
    assert 'PLUGIN_ID = "astrbot_plugin_private_companion"' in identity
    assert 'PLUGIN_DISPLAY_NAME = "雪色的陪伴插件-聊天侧"' in identity
    assert 'PLUGIN_VERSION = "5.10.7"' in identity
