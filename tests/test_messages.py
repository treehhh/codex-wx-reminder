from codex_wx_reminder.config import AppConfig
from codex_wx_reminder.messages import (
    build_approval_message,
    build_completion_message,
    mentioned_mobiles,
    redact_sensitive,
)


def test_completion_message_uses_codex_notify_payload():
    payload = {
        "type": "agent-turn-complete",
        "thread-id": "thread-1234567890",
        "turn-id": "turn-abcdef",
        "cwd": "C:/work/project",
        "input-messages": ["earlier context", "please fix the build"],
        "last-assistant-message": "All requested changes are implemented and tests pass.",
    }

    notification = build_completion_message(payload)

    assert notification is not None
    assert notification.kind == "completion"
    assert "Codex 任务完成" in notification.content
    assert "C:/work/project" not in notification.content
    assert "thread-1234567890" not in notification.content
    assert "turn-abcdef" not in notification.content
    assert "please fix the build" in notification.content
    assert "earlier context" not in notification.content
    assert "All requested changes are implemented" in notification.content


def test_non_completion_notify_event_is_ignored():
    assert build_completion_message({"type": "other"}) is None


def test_completion_message_fallback_summary_omits_turn_wording():
    notification = build_completion_message({"type": "agent-turn-complete"})

    assert notification is not None
    assert "Turn complete." not in notification.content
    assert "任务已完成。" in notification.content


def test_permission_request_message_omits_raw_command_and_includes_reason():
    event = {
        "hook_event_name": "PermissionRequest",
        "session_id": "session-1",
        "turn_id": "turn-1",
        "cwd": "C:/work/project",
        "tool_name": "Bash",
        "tool_input": {
            "command": "Remove-Item -Recurse C:/secret",
            "description": "needs filesystem access",
        },
    }

    notification = build_approval_message(event)

    assert notification is not None
    assert notification.kind == "approval"
    assert "Codex 需要人工确认" in notification.content
    assert "C:/work/project" not in notification.content
    assert "session-1" not in notification.content
    assert "turn-1" not in notification.content
    assert "Bash" in notification.content
    assert "needs filesystem access" in notification.content
    assert "Remove-Item" not in notification.content


def test_non_permission_request_hook_is_ignored():
    assert build_approval_message({"hook_event_name": "Stop"}) is None


def test_redact_sensitive_values():
    text = (
        "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=abcdef "
        "token=secret password=hunter2 api_key=abc123"
    )

    redacted = redact_sensitive(text)

    assert "abcdef" not in redacted
    assert "hunter2" not in redacted
    assert "abc123" not in redacted
    assert "key=***" in redacted
    assert "password=***" in redacted


def test_mention_policy_defaults_to_approval_only():
    config = AppConfig(
        webhook_url="http://example.test",
        mention_mobile="13800138000",
    )

    assert mentioned_mobiles(config, "approval") == ["13800138000"]
    assert mentioned_mobiles(config, "completion") == []


def test_mention_policy_always_and_never():
    always = AppConfig(
        webhook_url="http://example.test",
        mention_mobile="13800138000",
        mention_policy="always",
    )
    never = AppConfig(
        webhook_url="http://example.test",
        mention_mobile="13800138000",
        mention_policy="never",
    )

    assert mentioned_mobiles(always, "completion") == ["13800138000"]
    assert mentioned_mobiles(never, "approval") == []
