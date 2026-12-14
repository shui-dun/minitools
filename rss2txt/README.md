# rss2txt

把 V2EX 的 AI、科技、生活分享话题转成纯文本，输出到指定 txt 文件，配合单行阅读器使用。目前支持 V2EX，后续可扩展其他平台。

## 安装

```bash
uv tool install . --editable --reinstall
```

## 使用

```bash
rss2txt                 # 抓取新内容，追加到输出文件末尾
rss2txt --dry-run       # 只打印结果，不写文件和状态
rss2txt --limit 1       # 本轮每个板块最多输出 1 条
rss2txt --config x.yaml # 指定配置文件
```

首次运行会自动创建 `~/.rss2txt.yaml`，默认输出到 `C:\Users\shuidun\f\cloud\misc\rss.txt`。

## 输出格式

- 每条内容之间用 `------------` 隔开
- 评论前和评论之间用 `******` 隔开
- 不输出来源、日期、网址
- 正文不超过 200 字，每条附 6 条评论，每条评论不超过 50 字
- 内容按板块轮转交错排列，不会连续堆同一个板块
- 新内容追加到文件末尾，旧内容保留

## 新旧内容不重复

- 以内容 ID 去重（V2EX 取链接里的 `t/数字`），不依赖发布时间
- `~/.rss2txt_state.json` 记录所有处理过的内容 ID，是新旧判断的唯一依据，**不要删除**
- 删除状态文件后，已有内容会被当成新内容重新输出
- 每个板块每轮最多输出 `max_items_per_feed` 条（默认 5），超出的条目留到下次继续输出
- 只有实际输出过的条目才会标记已读，不会丢内容
- 同一内容后来多了新评论不会再次输出；手动从 txt 删掉的条目也不会再出现

## 配置（`~/.rss2txt.yaml`）

| 字段 | 说明 | 默认 |
|---|---|---|
| `output_path` | 输出文件路径 | `C:\Users\shuidun\f\cloud\misc\rss.txt` |
| `max_items_per_feed` | 每个板块每轮最多输出条数 | `5` |
| `comments_per_item` | 每条内容附几条评论，0 表示不抓 | `6` |
| `body_limit` | 正文字符上限 | `200` |
| `comment_limit` | 单条评论字符上限 | `50` |
| `feeds` | 订阅列表，每项含 `type`、`name`、`url` | 见下 |

字段名写错或取值非法会直接报错，不会静默回退。

默认订阅的 V2EX 板块：科技、人工智能、OpenAI、职场、生活、生活方式、健康、情感、教育。

## 扩展新平台

1. 在 `src/rss2txt/sources/` 下实现 `Source` 子类，提供 `fetch_entries`、`fetch_comments`
2. 在 `sources/__init__.py` 注册
3. 配置里对应 feed 的 `type` 填平台名
