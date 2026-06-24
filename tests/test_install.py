import json
import sys

import tomlkit

from codex_wx_reminder.install import install


def test_install_writes_user_config_and_secret_file(tmp_path, monkeypatch):
    codex_home = tmp_path / ".codex"
    monkeypatch.setenv("CODEX_HOME", str(codex_home))

    install("https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=abc", "13800138000")

    config_doc = tomlkit.loads((codex_home / "config.toml").read_text(encoding="utf-8"))
    reminder_doc = tomlkit.loads((codex_home / "wx-reminder.toml").read_text(encoding="utf-8"))
    hooks = json.loads((codex_home / "hooks.json").read_text(encoding="utf-8"))

    assert config_doc["notify"] == [
        sys.executable,
        "-m",
        "codex_wx_reminder",
        "notify",
    ]
    assert reminder_doc["webhook_url"].endswith("key=abc")
    assert reminder_doc["mention_mobile"] == "13800138000"
    assert reminder_doc["mention_policy"] == "approval_only"
    assert hooks["hooks"]["PermissionRequest"][0]["matcher"] == ".*"
    assert hooks["hooks"]["PermissionRequest"][0]["hooks"][0]["command"] == (
        f'"{sys.executable}" -m codex_wx_reminder hook'
    )


def test_install_preserves_existing_notify_as_forward_notify(tmp_path, monkeypatch):
    codex_home = tmp_path / ".codex"
    codex_home.mkdir()
    (codex_home / "config.toml").write_text(
        'notify = ["python", "old_notify.py"]\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("CODEX_HOME", str(codex_home))

    install("https://example.test/webhook")

    config_doc = tomlkit.loads((codex_home / "config.toml").read_text(encoding="utf-8"))
    assert config_doc["forward_notify"] == ["python", "old_notify.py"]
    assert config_doc["notify"] == [
        sys.executable,
        "-m",
        "codex_wx_reminder",
        "notify",
    ]


def test_install_is_idempotent_for_permission_hook(tmp_path, monkeypatch):
    codex_home = tmp_path / ".codex"
    monkeypatch.setenv("CODEX_HOME", str(codex_home))

    install("https://example.test/webhook")
    install("https://example.test/webhook")

    hooks = json.loads((codex_home / "hooks.json").read_text(encoding="utf-8"))
    permission_groups = hooks["hooks"]["PermissionRequest"]
    commands = [
        handler["command"]
        for group in permission_groups
        for handler in group["hooks"]
    ]
    assert commands.count(f'"{sys.executable}" -m codex_wx_reminder hook') == 1
