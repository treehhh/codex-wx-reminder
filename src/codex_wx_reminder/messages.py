from __future__ import annotations

import re
from typing import Any

from .config import AppConfig
from .notification import Notification

MAX_CONTENT_CHARS = 3500
SUMMARY_CHARS = 900

SENSITIVE_PATTERNS = [
    re.compile(r"(?i)(key=)[^&\s]+"),
    re.compile(r"(?i)(token=)[^&\s]+"),
    re.compile(r"(?i)(api[_-]?key\s*[:=]\s*)[^\s,;]+"),
    re.compile(r"(?i)(password\s*[:=]\s*)[^\s,;]+"),
    re.compile(r"(?i)(secret\s*[:=]\s*)[^\s,;]+"),
]


def redact_sensitive(value: Any) -> str:
    text = str(value)
    for pattern in SENSITIVE_PATTERNS:
        text = pattern.sub(r"\1***", text)
    return text


def truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 12)].rstrip() + "\n...[truncated]"


def _line(label: str, value: Any) -> str:
    rendered = redact_sensitive(value if value not in (None, "") else "-")
    return f"{label}: {rendered}"


def build_completion_message(payload: dict[str, Any]) -> Notification | None:
    if payload.get("type") != "agent-turn-complete":
        return None

    last_message = truncate(
        redact_sensitive(payload.get("last-assistant-message") or "任务已完成。"),
        SUMMARY_CHARS,
    )
    input_messages = payload.get("input-messages") or []
    if isinstance(input_messages, list):
        current_input = input_messages[-1] if input_messages else ""
        user_input = truncate(redact_sensitive(current_input), 300)
    else:
        user_input = truncate(redact_sensitive(input_messages), 300)

    content = "\n".join(
        [
            "Codex 任务完成",
            _line("输入", user_input),
            "",
            last_message,
        ]
    )
    return Notification(kind="completion", content=truncate(content, MAX_CONTENT_CHARS))


def build_approval_message(event: dict[str, Any]) -> Notification | None:
    if event.get("hook_event_name") != "PermissionRequest":
        return None

    tool_input = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    reason = tool_input.get("description") or "Codex 请求执行需要你确认的操作。"
    content = "\n".join(
        [
            "Codex 需要人工确认",
            _line("工具", event.get("tool_name")),
            _line("原因", reason),
            "",
            "已隐藏完整命令/参数，避免在微信消息中泄露敏感信息。",
        ]
    )
    return Notification(kind="approval", content=truncate(content, MAX_CONTENT_CHARS))


def mentioned_mobiles(config: AppConfig, kind: str) -> list[str]:
    if not config.mention_mobile or config.mention_policy == "never":
        return []
    if config.mention_policy == "always":
        return [config.mention_mobile]
    if kind == "approval":
        return [config.mention_mobile]
    return []
