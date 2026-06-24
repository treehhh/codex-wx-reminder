from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import tomlkit


DEFAULT_TIMEOUT_SECONDS = 5.0
DEFAULT_MENTION_POLICY = "approval_only"
VALID_MENTION_POLICIES = {"approval_only", "always", "never"}


@dataclass(frozen=True)
class AppConfig:
    webhook_url: str
    mention_mobile: str | None = None
    mention_policy: str = DEFAULT_MENTION_POLICY
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    forward_notify: list[str] | None = None

    def __post_init__(self) -> None:
        if self.mention_policy not in VALID_MENTION_POLICIES:
            raise ValueError(
                "mention_policy must be one of: "
                + ", ".join(sorted(VALID_MENTION_POLICIES))
            )


def codex_home() -> Path:
    configured = os.environ.get("CODEX_HOME")
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".codex"


def reminder_config_path(home: Path | None = None) -> Path:
    return (home or codex_home()) / "wx-reminder.toml"


def codex_config_path(home: Path | None = None) -> Path:
    return (home or codex_home()) / "config.toml"


def hooks_path(home: Path | None = None) -> Path:
    return (home or codex_home()) / "hooks.json"


def load_config(home: Path | None = None) -> AppConfig:
    home = home or codex_home()
    file_values: dict[str, Any] = {}
    path = reminder_config_path(home)
    if path.exists():
        file_values = dict(tomlkit.loads(path.read_text(encoding="utf-8")))

    config_doc: dict[str, Any] = {}
    config_path = codex_config_path(home)
    if config_path.exists():
        config_doc = dict(tomlkit.loads(config_path.read_text(encoding="utf-8")))

    webhook_url = os.environ.get("CODEX_WX_WEBHOOK_URL") or file_values.get("webhook_url")
    if not webhook_url:
        raise RuntimeError(
            "Missing WeCom webhook. Set CODEX_WX_WEBHOOK_URL or run install."
        )

    mention_policy = str(
        os.environ.get("CODEX_WX_MENTION_POLICY")
        or file_values.get("mention_policy")
        or DEFAULT_MENTION_POLICY
    )
    mention_mobile = os.environ.get("CODEX_WX_MENTION_MOBILE") or file_values.get(
        "mention_mobile"
    )
    timeout_seconds = float(
        os.environ.get("CODEX_WX_TIMEOUT_SECONDS")
        or file_values.get("timeout_seconds")
        or DEFAULT_TIMEOUT_SECONDS
    )
    forward_notify = config_doc.get("forward_notify")
    if forward_notify is not None:
        forward_notify = [str(item) for item in forward_notify]

    return AppConfig(
        webhook_url=str(webhook_url),
        mention_mobile=str(mention_mobile) if mention_mobile else None,
        mention_policy=mention_policy,
        timeout_seconds=timeout_seconds,
        forward_notify=forward_notify,
    )


def write_reminder_config(
    webhook_url: str,
    mention_mobile: str | None = None,
    mention_policy: str = DEFAULT_MENTION_POLICY,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    home: Path | None = None,
) -> Path:
    AppConfig(
        webhook_url=webhook_url,
        mention_mobile=mention_mobile,
        mention_policy=mention_policy,
        timeout_seconds=timeout_seconds,
    )
    home = home or codex_home()
    home.mkdir(parents=True, exist_ok=True)
    path = reminder_config_path(home)
    doc = tomlkit.document()
    doc.add(tomlkit.comment("Local Codex WeCom reminder config. Do not commit."))
    doc["webhook_url"] = webhook_url
    if mention_mobile:
        doc["mention_mobile"] = mention_mobile
    doc["mention_policy"] = mention_policy
    doc["timeout_seconds"] = timeout_seconds
    path.write_text(tomlkit.dumps(doc), encoding="utf-8")
    return path
