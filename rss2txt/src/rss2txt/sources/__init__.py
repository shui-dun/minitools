"""平台注册表。"""

from __future__ import annotations

from .base import Entry, Source
from .v2ex import V2EXSource

__all__ = ["Entry", "Source", "get_source", "available_platforms"]

_SOURCES: dict[str, Source] = {
    source.platform: source for source in (V2EXSource(),)
}


def get_source(platform: str) -> Source:
    try:
        return _SOURCES[platform]
    except KeyError as exc:
        supported = ", ".join(sorted(_SOURCES))
        raise ValueError(
            f"未知的平台类型：{platform!r}，目前支持：{supported}"
        ) from exc


def available_platforms() -> list[str]:
    return sorted(_SOURCES)
