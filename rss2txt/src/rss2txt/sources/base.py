"""平台适配层基类。

新增平台时：在 sources/ 下实现一个 Source 子类，并在 sources/__init__.py 注册。
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass

import requests

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)


@dataclass(frozen=True)
class Entry:
    """平台无关的一条内容。"""

    id: str
    title: str
    link: str
    timestamp: int
    content_html: str


def get_with_retry(
    session: requests.Session, url: str, *, retries: int = 2, timeout: int = 20
) -> requests.Response:
    """带简单重试的 GET，用于应对平台的临时限流。"""

    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = session.get(url, timeout=timeout)
            if response.status_code == 200:
                return response
            last_error = requests.HTTPError(f"HTTP {response.status_code}：{url}")
        except requests.RequestException as exc:
            last_error = exc
        if attempt < retries:
            time.sleep(2 * (attempt + 1))
    raise last_error if last_error else RuntimeError(f"请求失败：{url}")


class Source(ABC):
    """一个平台的抓取适配器。"""

    platform: str = ""

    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def key(self, entry: Entry) -> str:
        """去重键。带上平台前缀，避免不同平台 ID 撞车。"""

        return f"{self.platform}:{entry.id}"

    @abstractmethod
    def fetch_entries(self, feed_url: str) -> list[Entry]:
        """解析 feed，返回内容列表。"""

    def fetch_comments(self, link: str, limit: int) -> list[str]:
        """抓评论；不支持评论的平台保持默认返回空列表。"""

        return []
