# 项目：早安播报短视频自动化工作流

## 项目目标

每日批量生成一条「早安治愈系」短视频，发到抖音。极简工作流：Claude 写文案 → Edge TTS 配音 → Pexels 图库做画面 → 本地 BGM 库选乐 → FFmpeg 合成 1080×1920 短视频。

## 技术栈（已敲定，未经用户同意不要换）

- 包管理：**uv**（不要换 poetry/pip/pdm）
- Python：3.12
- 文案：Anthropic Claude API（`anthropic` SDK，走本地代理 `ANTHROPIC_BASE_URL=http://127.0.0.1:15721`）
- TTS：`edge-tts`（免费、零 key、晓晓音色）
- 图库：Pexels API
- 视频合成：FFmpeg via `subprocess`（不用 `ffmpeg-python`，纯命令行字符串）
- BGM：本地 `assets/music/` 库

## 协作规则（详见 ~/.claude/projects/.../memory/feedback_workflow_rules.md）

- 改现有文件 / 重命名 / 删除 → AskUserQuestion 给 2-4 选项
- 新建文件 → 一句话告知后直建
- 不可逆操作 → 必须文字 yes 确认
- 安装依赖 → 先问包名+用途
- 选型分歧 → 列 2-3 方案权衡
- commit / push → 用户明说才执行

## 视频规格

- 尺寸：1080×1920（9:16 竖屏）
- 时长：30s（可在 `config.yaml` 调）
- 字幕：思源黑体 / 抖音美好体，居中靠下
- 音频：TTS 1.0×、BGM 0.3×（避免盖人声）

## 不要做的事

- 不要在 MVP 引入 ComfyUI / Dify / n8n
- 不要在 MVP 用 AI 生图（先 Pexels 图库走通流程）
- 不要做数字人 / 口型同步
- 不要做多平台分发（只发抖音）
- 不要自动 commit / push（规则 E3/E4）
