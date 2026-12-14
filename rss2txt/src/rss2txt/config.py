"""配置读写。

配置文件固定放在家目录：~/.rss2txt.yaml。首次运行时会自动创建一份
带默认输出路径和默认订阅源的配置。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from .sources import get_source

CONFIG_PATH = Path.home() / ".rss2txt.yaml"

# 默认只订阅 V2EX 中与 AI、科技、生活分享相关的板块
DEFAULT_FEEDS: list[dict[str, str]] = [
    {"type": "v2ex", "name": "V2EX · 科技", "url": "https://www.v2ex.com/feed/tech.xml"},
    {"type": "v2ex", "name": "V2EX · 人工智能", "url": "https://www.v2ex.com/feed/aigc.xml"},
    {"type": "v2ex", "name": "V2EX · OpenAI", "url": "https://www.v2ex.com/feed/openai.xml"},
    {"type": "v2ex", "name": "V2EX · 职场", "url": "https://www.v2ex.com/feed/career.xml"},
    {"type": "v2ex", "name": "V2EX · 生活", "url": "https://www.v2ex.com/feed/life.xml"},
    {"type": "v2ex", "name": "V2EX · 生活方式", "url": "https://www.v2ex.com/feed/lifestyle.xml"},
    {"type": "v2ex", "name": "V2EX · 健康", "url": "https://www.v2ex.com/feed/fit.xml"},
    {"type": "v2ex", "name": "V2EX · 情感", "url": "https://www.v2ex.com/feed/emotion.xml"},
    {"type": "v2ex", "name": "V2EX · 教育", "url": "https://www.v2ex.com/feed/edu.xml"},
]

DEFAULT_OUTPUT_PATH = r"C:\Users\shuidun\f\cloud\misc\rss.txt"

# 运行参数的默认值只在这里定义一份：创建配置、读取缺省字段都以它为准
DEFAULTS: dict[str, int] = {
    "max_items_per_feed": 5,
    "comments_per_item": 6,
    "body_limit": 200,
    "comment_limit": 50,
}

# 允许出现在配置文件里的字段；写错字段名会直接报错，避免“以为配了其实没生效”
_KNOWN_KEYS = {"output_path", "feeds", *DEFAULTS}
_FEED_KEYS = {"type", "name", "url"}


@dataclass(frozen=True)
class Feed:
    """一个订阅源。"""

    type: str
    name: str
    url: str


@dataclass(frozen=True)
class Config:
    """运行配置。"""

    output_path: Path
    feeds: list[Feed]
    max_items_per_feed: int
    comments_per_item: int
    body_limit: int
    comment_limit: int


def _default_config_dict() -> dict:
    return {
        "output_path": DEFAULT_OUTPUT_PATH,
        **DEFAULTS,
        "feeds": DEFAULT_FEEDS,
    }


def _write_default_config(path: Path) -> None:
    header = (
        "# rss2txt 配置文件\n"
        "# output_path：生成的 txt 路径；每轮新内容会追加到文件末尾，旧内容保留。\n"
        "# max_items_per_feed：每个板块每轮最多输出几条（首次运行也只输出这么多）。\n"
        "# comments_per_item：每条内容附几条评论（0 表示不抓评论）。\n"
        "# body_limit / comment_limit：正文和单条评论的字符上限。\n"
        "# feeds[].type：平台类型，目前支持 v2ex。\n"
    )
    body = yaml.safe_dump(
        _default_config_dict(),
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header + body, encoding="utf-8")


def _require_int(name: str, value, minimum: int) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"配置项 {name} 必须是整数，当前值：{value!r}")
    if value < minimum:
        raise ValueError(f"配置项 {name} 必须 >= {minimum}，当前值：{value}")
    return value


def load_config(path: Path | None = None) -> tuple[Config, bool]:
    """读取配置；不存在时创建默认配置。

    返回 (配置对象, 是否本次新建)。配置文件字段写错或取值非法时直接报错，
    不会静默回退到默认值。
    """

    config_path = Path(path) if path is not None else CONFIG_PATH
    created = False
    if not config_path.exists():
        _write_default_config(config_path)
        created = True

    try:
        data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"配置文件 YAML 解析失败：{config_path}\n{exc}") from exc

    if not isinstance(data, dict):
        raise ValueError(f"配置文件格式不正确，应为键值对：{config_path}")

    unknown = set(data) - _KNOWN_KEYS
    if unknown:
        raise ValueError(
            f"配置文件 {config_path} 中存在未知字段：{', '.join(sorted(unknown))}。"
            "请检查是否拼写错误。"
        )

    if "output_path" not in data or not str(data["output_path"]).strip():
        raise ValueError(f"配置文件 {config_path} 缺少 output_path")

    if "feeds" not in data:
        raise ValueError(f"配置文件 {config_path} 缺少 feeds")
    raw_feeds = data["feeds"]
    if not isinstance(raw_feeds, list) or not raw_feeds:
        raise ValueError(f"配置项 feeds 必须是非空列表：{config_path}")

    feeds: list[Feed] = []
    for index, item in enumerate(raw_feeds, 1):
        if not isinstance(item, dict) or set(item) != _FEED_KEYS:
            raise ValueError(
                f"feeds 第 {index} 项格式不正确，应只包含 type/name/url 三个字段"
            )
        platform = str(item["type"]).strip()
        name, url = str(item["name"]).strip(), str(item["url"]).strip()
        if not platform or not name or not url:
            raise ValueError(f"feeds 第 {index} 项的 type/name/url 不能为空")
        try:
            get_source(platform)
        except ValueError as exc:
            raise ValueError(f"feeds 第 {index} 项：{exc}") from exc
        feeds.append(Feed(type=platform, name=name, url=url))

    def get_int(name: str, minimum: int) -> int:
        return _require_int(name, data.get(name, DEFAULTS[name]), minimum)

    config = Config(
        output_path=Path(str(data["output_path"])).expanduser(),
        feeds=feeds,
        max_items_per_feed=get_int("max_items_per_feed", 1),
        comments_per_item=get_int("comments_per_item", 0),
        body_limit=get_int("body_limit", 1),
        comment_limit=get_int("comment_limit", 1),
    )
    return config, created
