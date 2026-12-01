"""渲染逻辑的单元测试。"""

from pathlib import Path

from rss2txt.config import DEFAULTS, Config, Feed
from rss2txt.main import interleave
from rss2txt.output import prepend_blocks
from rss2txt.render import html_to_text, join_blocks, render_item, truncate
from rss2txt.sources import Entry, get_source


def make_config() -> Config:
    return Config(
        output_path=Path("out.txt"),
        feeds=[
            Feed(type="v2ex", name="V2EX · 科技", url="https://www.v2ex.com/feed/tech.xml")
        ],
        **DEFAULTS,
    )


def make_entry(body: str = "<p>正文</p>") -> Entry:
    return Entry(
        id="1261384",
        title="测试标题",
        link="https://www.v2ex.com/t/1261384",
        timestamp=1764558000,
        content_html=body,
    )


def test_truncate_adds_ellipsis():
    text = truncate("字" * 300, 200)
    assert len(text) == 201
    assert text.endswith("…")


def test_render_item_has_no_url_or_time():
    comments = ["第一条评论", "第二条评论", "第三条评论"]
    text = render_item(make_entry(), comments, make_config())
    assert "https://www.v2ex.com" not in text
    assert "2026-" not in text
    assert "V2EX" not in text


def test_render_item_uses_comment_separator():
    comments = ["第一条评论", "第二条评论", "第三条评论"]
    text = render_item(make_entry(), comments, make_config())
    # 评论开头 1 个 + 评论之间 2 个
    assert text.count("******") == 3
    assert "评论：" not in text


def test_render_item_skips_body_equal_to_title():
    text = render_item(make_entry("<p>测试标题</p>"), [], make_config())
    assert text.count("测试标题") == 1


def test_html_to_text_drops_image_lines():
    html = "<p>正文</p><p>1.png</p><p>https://example.com/a.jpg</p>"
    assert html_to_text(html) == "正文"


def test_render_item_strips_inline_urls():
    comments = ["看这个 https://example.com/x 不错"]
    text = render_item(
        make_entry("<p>正文见 https://example.com/y 谢谢</p>"), comments, make_config()
    )
    assert "https://" not in text
    assert "谢谢" in text
    assert "不错" in text


def test_interleave_round_robin():
    source = get_source("v2ex")

    def entry(item_id: str) -> Entry:
        return Entry(
            id=item_id,
            title=item_id,
            link=f"https://www.v2ex.com/t/{item_id}",
            timestamp=0,
            content_html="",
        )

    buckets = [
        [(source, entry("1")), (source, entry("2"))],
        [(source, entry("3"))],
        [(source, entry("4")), (source, entry("5"))],
    ]
    ids = [item.id for _, item in interleave(buckets)]
    assert ids == ["1", "3", "4", "2", "5"]


def test_join_blocks_uses_item_separator():
    text = join_blocks(["a", "b"])
    assert "\n\n------------\n\n" in text


def test_prepend_blocks_keeps_old_content():
    text = prepend_blocks("旧内容\n", ["新内容"])
    assert text.startswith("新内容")
    assert text.endswith("旧内容\n")
