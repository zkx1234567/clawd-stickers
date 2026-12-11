# Clawd 像素表情包（40 张）

| 目录 | 用途 | 规格 |
|---|---|---|
| `pack/telegram/webm/` | Telegram 视频贴纸（动） | 512×512 VP9 + 透明，30fps，≤3 秒，每张 <20 KB |
| `pack/telegram/png/` | Telegram 静态贴纸 | 512×512 PNG |
| `pack/gif/` | 微信 / QQ 动图 | 240×240 透明 GIF |
| `pack/png/` | 高清静图 | 480×480 PNG |

`sheet.png` / `sheet_dark.png`：浅色 / 深色聊天底总览；`frames.png`：25–40 号逐帧检查图。

重新生成：`E:\Claude\BlueCloud\.venv\Scripts\python.exe make_stickers.py`（可带编号只导出部分，如 `... make_stickers.py 25 31`）

## 风格约定
- 表情眼也用整格：^ ^、> <、— —、大眼高光、爱心眼等（2026-12-11 用户收回“只用竖条眼”）
- 大像素：场景画在 26×22 粗网格（一格 = Clawd 一个身体单位），眼睛、表情、道具都用整格色块；字幕和小字在 80×80 细网格
- Telegram 式模切：1 像素白边，Telegram 版另加 1 像素半透明落影
- 字幕：自绘像素字体 + Claude Code 输入框（橙色 `>`、语法高亮、闪烁光标），无中文
- 每张 ≤3 秒（Telegram 视频贴纸上限）

## 上传到 Telegram
在 Telegram 里找 @Stickers 机器人 → `/newvideo` 新建视频贴纸包 → 逐个发送 `pack/telegram/webm/*.webm` 并给每张配一个 emoji → `/publish`。
旧的细像素版脚本：legacy/make_stickers_fine_pixels.py

`icon_50.png`：表情专辑图标（50×50 透明 PNG，平滑边缘、无白边）。

## 声明
Clawd 是 Anthropic 的 Claude Code 吉祥物。本仓库为个人同人创作，与 Anthropic 无关联。
