"""输出文件读写：新内容追加到末尾，旧内容保留。"""

from __future__ import annotations

from pathlib import Path

from .render import ITEM_SEPARATOR, join_blocks


def append_blocks(old_text: str, blocks: list[str]) -> str:
    """把新内容拼到旧内容后面。"""

    new_part = join_blocks(blocks)
    if not old_text.strip():
        return new_part + "\n"
    return f"{old_text.rstrip()}\n\n{ITEM_SEPARATOR}\n\n{new_part}\n"


def write_output(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # 固定使用 \n 换行，避免 Windows 下被转成 \r\n
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def read_output(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="ignore")
