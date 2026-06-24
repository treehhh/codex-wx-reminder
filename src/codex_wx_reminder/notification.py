from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Notification:
    kind: str
    content: str
    mention_mobiles: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class SendResult:
    ok: bool
    message: str = ""
