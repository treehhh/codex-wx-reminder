import json
import subprocess
import sys

import tomlkit


def test_notify_returns_zero_when_config_missing(tmp_path):
    payload = json.dumps({"type": "agent-turn-complete", "last-assistant-message": "done"})

    result = subprocess.run(
        [sys.executable, "-m", "codex_wx_reminder", "notify", payload],
        env={"CODEX_HOME": str(tmp_path / ".codex")},
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0


def test_hook_returns_zero_when_stdin_is_invalid_json(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "codex_wx_reminder", "hook"],
        input="{invalid",
        env={"CODEX_HOME": str(tmp_path / ".codex")},
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0


def test_doctor_redacts_webhook_key(tmp_path):
    codex_home = tmp_path / ".codex"
    codex_home.mkdir()
    (codex_home / "wx-reminder.toml").write_text(
        'webhook_url = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=abcdef"\n',
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, "-m", "codex_wx_reminder", "doctor"],
        env={"CODEX_HOME": str(codex_home)},
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0
    assert "abcdef" not in result.stdout
    assert "key=***" in result.stdout


def test_notify_forwards_unsupported_events_to_existing_notify(tmp_path):
    codex_home = tmp_path / ".codex"
    codex_home.mkdir()
    output_path = tmp_path / "forwarded.txt"
    forwarder = tmp_path / "forwarder.py"
    forwarder.write_text(
        "import pathlib, sys\n"
        f"pathlib.Path({str(output_path)!r}).write_text(sys.argv[1], encoding='utf-8')\n",
        encoding="utf-8",
    )
    config = tomlkit.document()
    config["forward_notify"] = [sys.executable, str(forwarder)]
    (codex_home / "config.toml").write_text(tomlkit.dumps(config), encoding="utf-8")
    (codex_home / "wx-reminder.toml").write_text(
        'webhook_url = "http://127.0.0.1:1/webhook"\n',
        encoding="utf-8",
    )
    payload = json.dumps({"type": "future-event"})

    result = subprocess.run(
        [sys.executable, "-m", "codex_wx_reminder", "notify", payload],
        env={"CODEX_HOME": str(codex_home)},
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0
    assert output_path.read_text(encoding="utf-8") == payload
