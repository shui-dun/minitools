"""把内容渲染成纯文本。"""

from __future__ import annotations

import re

from bs4 import BeautifulSoup

from .config import Config
from .sources import Entry

# 条目之间、评论之间的分隔符（用户指定的格式）
ITEM_SEPARATOR = "------------"
COMMENT_SEPARATOR = "******"

# 网址对单行阅读器没有意义，正文和评论里出现时都直接去掉
_URL_RE = re.compile(r"https?://\S+")

# 图片文件名对纯文本阅读没有意义，整行丢弃
_IMAGE_LINE_RE = re.compile(r"^\S+\.(?:png|jpe?g|gif|webp|bmp|svg)$", re.IGNORECASE)


def strip_urls(text: str) -> str:
    """去掉文本里的网址。"""

    return re.sub(r"[ \t]{2,}", " ", _URL_RE.sub("", text)).strip()


def html_to_text(html: str) -> str:
    """把 HTML 正文转成按段落分行的纯文本，不硬折行。"""

    if not html:
        return ""

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "img"]):
        tag.decompose()

    text = soup.get_text("\n")
    lines = []
    for line in text.split("\n"):
        line = _URL_RE.sub("", line)
        line = re.sub(r"[ \t\r\f\v]+", " ", line).strip()
        if line and not _IMAGE_LINE_RE.match(line):
            lines.append(line)
    return "\n".join(lines)


def truncate(text: str, limit: int) -> str:
    """截断到 limit 个字符以内；超长时补省略号。"""

    text = text.strip()
    if limit > 0 and len(text) > limit:
        return text[:limit].rstrip() + "…"
    return text


def render_item(
    entry: Entry,
    comments: list[str],
    config: Config,
) -> str:
    """渲染单条内容：标题、正文、评论。

    不输出来源、时间和网址——去重用的是内容 ID，这些信息没有用处。
    """

    body = truncate(html_to_text(entry.content_html), config.body_limit)
    # V2EX 有些主题正文和标题完全一样，避免重复显示
    if body == entry.title.strip():
        body = ""

    lines = [entry.title]
    if body:
        lines.extend(["", body])

    trimmed_comments = [
        truncate(strip_urls(comment), config.comment_limit)
        for comment in comments
        if comment.strip()
    ]
    if trimmed_comments:
        # 评论区用 ****** 起头，评论之间也用 ****** 隔开
        joined = f"\n{COMMENT_SEPARATOR}\n".join(trimmed_comments)
        lines.extend(["", COMMENT_SEPARATOR, joined])

    return "\n".join(lines).strip()


def join_blocks(blocks: list[str]) -> str:
    """用条目分隔符把多条内容拼起来。"""

    return f"\n\n{ITEM_SEPARATOR}\n\n".join(blocks)
