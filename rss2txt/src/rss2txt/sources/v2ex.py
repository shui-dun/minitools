"""V2EX 平台适配器。"""

from __future__ import annotations

import calendar
import re
import time

import feedparser
from bs4 import BeautifulSoup

from .base import Entry, Source, get_with_retry

# 主题链接形如 https://www.v2ex.com/t/1261384#reply3
TOPIC_RE = re.compile(r"v2ex\.com/t/(\d+)")


class V2EXSource(Source):
    platform = "v2ex"

    def fetch_entries(self, feed_url: str) -> list[Entry]:
        response = get_with_retry(self.session, feed_url)
        parsed = feedparser.parse(response.content)
        if parsed.bozo and not parsed.entries:
            raise ValueError(f"RSS 解析失败：{parsed.get('bozo_exception')}")

        entries: list[Entry] = []
        for item in parsed.entries:
            link = (item.get("link") or "").split("#")[0]
            match = TOPIC_RE.search(link) or TOPIC_RE.search(item.get("id", ""))
            if not match:
                continue

            parsed_time = item.get("updated_parsed") or item.get("published_parsed")
            timestamp = calendar.timegm(parsed_time) if parsed_time else int(time.time())

            content_html = ""
            if item.get("content"):
                content_html = item.content[0].get("value", "")
            if not content_html:
                content_html = item.get("summary", "")

            entries.append(
                Entry(
                    id=match.group(1),
                    title=(item.get("title") or "").strip(),
                    link=link,
                    timestamp=timestamp,
                    content_html=content_html,
                )
            )
        return entries

    def fetch_comments(self, link: str, limit: int) -> list[str]:
        if limit <= 0:
            return []

        response = get_with_retry(self.session, link)
        soup = BeautifulSoup(response.text, "html.parser")

        comments: list[str] = []
        seen: set[str] = set()
        for node in soup.select("div.reply_content"):
            text = " ".join(node.get_text(" ", strip=True).split())
            # V2EX 的 @ 提及在 HTML 里是独立标签，取文本时会多出空格
            text = re.sub(r"@\s+", "@", text)
            if not text or text in seen:
                continue
            seen.add(text)
            comments.append(text)
            if len(comments) >= limit:
                break
        return comments
