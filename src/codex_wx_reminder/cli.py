from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

from .config import AppConfig, codex_config_path, codex_home, hooks_path, load_config
from .install import install
from .messages import (
    build_approval_message,
    build_completion_message,
    mentioned_mobiles,
    redact_sensitive,
)
from .notification import Notification, SendResult
from .wecom import send_wecom_text


def debug_enabled() -> bool:
    return os.environ.get("CODEX_WX_DEBUG") == "1"


def debug(message: str) -> None:
    if debug_enabled():
        print(redact_sensitive(message), file=sys.stderr)


def _send(notification: Notification) -> SendResult:
    config = load_config()
    notification = Notification(
        kind=notification.kind,
        content=notification.content,
        mention_mobiles=mentioned_mobiles(config, notification.kind),
    )
    result = send_wecom_text(config, notification)
    if not result.ok:
        debug(result.message)
    return result


def _forward_notify(config: AppConfig, raw_json: str) -> None:
    if not config.forward_notify:
        return
    try:
        subprocess.run(
            [*config.forward_notify, raw_json],
            check=False,
            timeout=config.timeout_seconds,
        )
    except Exception as exc:
        debug(f"forward_notify failed: {exc}")


def cmd_notify(args: argparse.Namespace) -> int:
    raw_json = args.codex_json
    config: AppConfig | None = None
    try:
        payload = json.loads(raw_json)
        try:
            config = load_config()
        except Exception as exc:
            debug(f"load config failed: {exc}")
        notification = build_completion_message(payload)
        if notification is not None and config is not None:
            notification = Notification(
                kind=notification.kind,
                content=notification.content,
                mention_mobiles=mentioned_mobiles(config, notification.kind),
            )
            result = send_wecom_text(config, notification)
            if not result.ok:
                debug(result.message)
        if config is not None:
            _forward_notify(config, raw_json)
    except Exception as exc:
        debug(f"notify failed: {exc}")
    return 0


def cmd_hook(_: argparse.Namespace) -> int:
    try:
        raw = sys.stdin.read()
        event = json.loads(raw or "{}")
        notification = build_approval_message(event)
        if notification is not None:
            _send(notification)
    except Exception as exc:
        debug(f"hook failed: {exc}")
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    home = install(
        args.webhook_url,
        mention_mobile=args.mention_mobile,
        mention_policy=args.mention_policy,
        timeout_seconds=args.timeout_seconds,
    )
    print(f"Installed Codex WeCom reminder in {home}")
    print("Open /hooks in Codex once to review and trust the PermissionRequest hook.")
    return 0


def cmd_send_test(_: argparse.Namespace) -> int:
    result = _send(Notification(kind="approval", content="Codex 微信提醒测试消息"))
    if result.ok:
        print("Test message sent.")
        return 0
    print(f"Test message failed: {redact_sensitive(result.message)}", file=sys.stderr)
    return 1


def cmd_doctor(_: argparse.Namespace) -> int:
    home = codex_home()
    print(f"CODEX_HOME: {home}")
    print(f"config.toml: {codex_config_path(home)}")
    print(f"hooks.json: {hooks_path(home)}")
    try:
        config = load_config(home)
    except Exception as exc:
        print(f"config: ERROR {redact_sensitive(exc)}")
        return 1
    print(f"webhook_url: {redact_sensitive(config.webhook_url)}")
    print(f"mention_mobile: {config.mention_mobile or '-'}")
    print(f"mention_policy: {config.mention_policy}")
    print(f"timeout_seconds: {config.timeout_seconds:g}")
    print(f"forward_notify: {'yes' if config.forward_notify else 'no'}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codex-wx-reminder",
        description="Send WeCom reminders for local Codex task completion and approvals.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    install_parser = subparsers.add_parser("install")
    install_parser.add_argument("--webhook-url", required=True)
    install_parser.add_argument("--mention-mobile")
    install_parser.add_argument(
        "--mention-policy",
        choices=["approval_only", "always", "never"],
        default="approval_only",
    )
    install_parser.add_argument("--timeout-seconds", type=float, default=5.0)
    install_parser.set_defaults(func=cmd_install)

    notify_parser = subparsers.add_parser("notify")
    notify_parser.add_argument("codex_json")
    notify_parser.set_defaults(func=cmd_notify)

    hook_parser = subparsers.add_parser("hook")
    hook_parser.set_defaults(func=cmd_hook)

    send_test_parser = subparsers.add_parser("send-test")
    send_test_parser.set_defaults(func=cmd_send_test)

    doctor_parser = subparsers.add_parser("doctor")
    doctor_parser.set_defaults(func=cmd_doctor)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
