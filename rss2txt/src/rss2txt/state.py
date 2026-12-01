"""已读状态：记录处理过的内容 ID，保证新旧内容不重复。"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

STATE_PATH = Path.home() / ".rss2txt_state.json"


def load_state(path: Path | None = None) -> dict:
    """读取状态文件。

    状态文件损坏时直接报错，不会悄悄重建——重建会让所有旧内容被当成新的。
    """

    state_path = Path(path) if path is not None else STATE_PATH
    if not state_path.exists():
        return {"seen": {}, "last_run": None}

    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"状态文件损坏：{state_path}\n"
            "可删除该文件后重试，但已有内容会被当成新内容重新输出。"
        ) from exc

    if not isinstance(data, dict) or not isinstance(data.get("seen"), dict):
        raise ValueError(f"状态文件格式不正确：{state_path}")
    return data


def save_state(data: dict, path: Path | None = None) -> None:
    """原子写入状态文件，避免中途退出时写坏。"""

    state_path = Path(path) if path is not None else STATE_PATH
    state_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=state_path.parent, prefix=".rss2txt_state", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=1, sort_keys=True)
        os.replace(tmp_name, state_path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
