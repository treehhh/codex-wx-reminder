from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import tomlkit

from .config import (
    DEFAULT_MENTION_POLICY,
    DEFAULT_TIMEOUT_SECONDS,
    codex_config_path,
    codex_home,
    hooks_path,
    write_reminder_config,
)


def notify_command() -> list[str]:
    return [sys.executable, "-m", "codex_wx_reminder", "notify"]


def hook_command() -> str:
    return f'"{sys.executable}" -m codex_wx_reminder hook'


def _load_toml(path: Path):
    if path.exists():
        return tomlkit.loads(path.read_text(encoding="utf-8"))
    return tomlkit.document()


def _write_codex_config(home: Path) -> None:
    path = codex_config_path(home)
    doc = _load_toml(path)
    desired = notify_command()
    existing = doc.get("notify")
    if existing is not None and list(existing) != desired and "forward_notify" not in doc:
        doc["forward_notify"] = list(existing)
    doc["notify"] = desired
    path.write_text(tomlkit.dumps(doc), encoding="utf-8")


def _load_hooks(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"hooks": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def _write_hooks(home: Path) -> None:
    path = hooks_path(home)
    data = _load_hooks(path)
    data.setdefault("hooks", {})
    groups = data["hooks"].setdefault("PermissionRequest", [])
    desired_command = hook_command()

    for group in groups:
        for handler in group.get("hooks", []):
            if handler.get("type") == "command" and handler.get("command") == desired_command:
                path.write_text(
                    json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                return

    groups.append(
        {
            "matcher": ".*",
            "hooks": [
                {
                    "type": "command",
                    "command": desired_command,
                    "timeout": 5,
                    "statusMessage": "Sending WeCom approval reminder",
                }
            ],
        }
    )
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def install(
    webhook_url: str,
    mention_mobile: str | None = None,
    mention_policy: str = DEFAULT_MENTION_POLICY,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> Path:
    home = codex_home()
    home.mkdir(parents=True, exist_ok=True)
    write_reminder_config(
        webhook_url,
        mention_mobile=mention_mobile,
        mention_policy=mention_policy,
        timeout_seconds=timeout_seconds,
        home=home,
    )
    _write_codex_config(home)
    _write_hooks(home)
    return home
