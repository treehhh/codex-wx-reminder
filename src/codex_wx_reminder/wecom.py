from __future__ import annotations

import json
import urllib.error
import urllib.request

from .config import AppConfig
from .messages import redact_sensitive
from .notification import Notification, SendResult


def send_wecom_text(config: AppConfig, notification: Notification) -> SendResult:
    payload: dict[str, object] = {
        "msgtype": "text",
        "text": {
            "content": notification.content,
        },
    }
    if notification.mention_mobiles:
        payload["text"]["mentioned_mobile_list"] = notification.mention_mobiles  # type: ignore[index]

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        config.webhook_url,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=config.timeout_seconds) as response:
            body = response.read().decode("utf-8", errors="replace")
            if response.status < 200 or response.status >= 300:
                return SendResult(False, f"HTTP {response.status}: {redact_sensitive(body)}")
            try:
                parsed = json.loads(body or "{}")
            except json.JSONDecodeError:
                parsed = {}
            if parsed.get("errcode", 0) not in (0, None):
                return SendResult(
                    False,
                    f"WeCom errcode {parsed.get('errcode')}: "
                    f"{redact_sensitive(parsed.get('errmsg', body))}",
                )
            return SendResult(True, "sent")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return SendResult(False, f"HTTP {exc.code}: {redact_sensitive(body)}")
    except Exception as exc:
        return SendResult(False, redact_sensitive(f"{type(exc).__name__}: {exc}"))
