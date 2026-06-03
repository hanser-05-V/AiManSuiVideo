# 早安播报短视频自动化工作流

每天自动生成一条「早安播报」短视频，发布到抖音。

## 流程

```
Claude 文案  →  Edge TTS 人声+SRT  ┐
Pexels 图库  →  Ken Burns 动态图   ├→ FFmpeg 合成 → 1080×1920 mp4
本地 BGM 库                        ┘
```

## 环境

- Windows 11
- Python 3.12（由 uv 管理）
- FFmpeg 8.x
- uv 0.11+

## 快速开始

```bash
# 安装依赖（首次）
uv sync

# 复制环境变量模板并填入 API key
cp .env.example .env
# 编辑 .env，填入 PEXELS_API_KEY

# 一键生成今日早安视频
uv run python -m src.pipeline
```

## 目录结构

```
src/                     # 源码
  pipeline.py            # 主入口
  content.py             # Claude 生成文案
  tts.py                 # Edge TTS 合成语音 + SRT
  images.py              # Pexels 图库拉取
  music.py               # BGM 选择
  video.py               # FFmpeg 合成
assets/
  music/                 # 预下载 BGM（gitignored）
  fonts/                 # 中文字幕字体（gitignored）
output/                  # 生成的成片（gitignored）
cache/                   # 中间产物（gitignored）
config.yaml              # 视频参数
```

## 里程碑

- [x] M0 项目骨架
- [ ] M1 文案生成
- [ ] M2 TTS 语音
- [ ] M3 图库拉取
- [ ] M4 BGM 选择
- [ ] M5 视频合成
- [ ] M6 端到端打通
- [ ] M7 抖音上传（推迟）
