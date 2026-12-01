"""rss2txt 命令行入口。"""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path

import click

from . import render
from .config import CONFIG_PATH, load_config
from .output import prepend_blocks, read_output, write_output
from .sources import Entry, Source, get_source
from .state import load_state, save_state

FEED_INTERVAL = 0.5  # 相邻 feed 请求间隔，避免触发限流
TOPIC_INTERVAL = 0.8  # 相邻主题页请求间隔


def interleave(
    buckets: list[list[tuple[Source, Entry]]],
) -> list[tuple[Source, Entry]]:
    """按板块轮转：先每板块第 1 条，再每板块第 2 条，依次类推。"""

    ordered: list[tuple[Source, Entry]] = []
    seen: set[str] = set()
    index = 0
    while True:
        progressed = False
        for bucket in buckets:
            if index >= len(bucket):
                continue
            progressed = True
            source, entry = bucket[index]
            key = source.key(entry)
            if key in seen:
                continue
            seen.add(key)
            ordered.append((source, entry))
        if not progressed:
            break
        index += 1
    return ordered


@click.command()
@click.option(
    "--config",
    "config_path",
    type=click.Path(path_type=Path, dir_okay=False),
    default=None,
    help=f"配置文件路径，默认 {CONFIG_PATH}",
)
@click.option(
    "--limit",
    type=int,
    default=None,
    help="本轮每个板块最多输出几条，覆盖配置文件里的 max_items_per_feed",
)
@click.option("--dry-run", is_flag=True, help="只打印结果，不写输出文件和状态文件")
def cli(config_path: Path | None, limit: int | None, dry_run: bool) -> None:
    """抓取订阅源，把新内容插到 txt 文件开头。"""

    try:
        config, created = load_config(config_path)
        state = load_state()
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc

    if created:
        path = config_path or CONFIG_PATH
        click.echo(f"已创建配置文件：{path}")
        click.echo(f"默认输出文件：{config.output_path}")

    per_feed_limit = limit if limit is not None else config.max_items_per_feed
    if per_feed_limit <= 0:
        raise click.ClickException("--limit 必须大于 0")

    old_text = read_output(config.output_path)
    known_keys = set(state["seen"])

    seen_now = int(time.time())
    buckets: list[list[tuple[Source, Entry]]] = []
    failed_feeds = 0

    for feed in config.feeds:
        source = get_source(feed.type)
        try:
            entries = source.fetch_entries(feed.url)
        except Exception as exc:  # 单个源失败不影响其他源
            failed_feeds += 1
            click.echo(f"[警告] {feed.name} 抓取失败：{exc}", err=True)
            buckets.append([])
            time.sleep(FEED_INTERVAL)
            continue

        unseen = [
            entry for entry in entries if source.key(entry) not in known_keys
        ]
        unseen.sort(key=lambda entry: entry.timestamp, reverse=True)
        buckets.append([(source, entry) for entry in unseen[:per_feed_limit]])

        time.sleep(FEED_INTERVAL)

    if failed_feeds == len(config.feeds):
        raise click.ClickException("所有源都抓取失败，请检查网络后重试")

    # 板块轮转交错输出，避免连续看同一个板块
    ordered = interleave(buckets)

    if not ordered:
        click.echo("没有新内容")
        return

    blocks: list[str] = []
    for index, (source, entry) in enumerate(ordered):
        comments: list[str] = []
        if config.comments_per_item > 0:
            try:
                comments = source.fetch_comments(entry.link, config.comments_per_item)
            except Exception as exc:
                click.echo(f"[警告] 评论抓取失败 {entry.link}：{exc}", err=True)
        blocks.append(render.render_item(entry, comments, config))
        if index < len(ordered) - 1:
            time.sleep(TOPIC_INTERVAL)

    if dry_run:
        click.echo(render.join_blocks(blocks))
        return

    write_output(config.output_path, prepend_blocks(old_text, blocks))

    # 只把真正输出过的条目标记已读；超出本轮上限的留到下次继续
    for source, entry in ordered:
        state["seen"][source.key(entry)] = seen_now
    state["last_run"] = datetime.now().isoformat(timespec="seconds")
    save_state(state)
    click.echo(f"新增 {len(blocks)} 条 -> {config.output_path}")
