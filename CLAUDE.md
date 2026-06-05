# 项目：早安播报短视频自动化工作流

> 这份 CLAUDE.md 是**项目说明 + 进度快照**。Claude Code 每次启动会自动加载，无需用户手动 resume，新会话即可接着干。

---

## 一句话目标

每日自动生成一条「早安治愈系」短视频（1080×1920，30s 左右），发布到抖音。

## 形态

```
Claude 文案  →  Edge TTS 人声+SRT  ┐
Pexels 图库  →  Ken Burns 动态图    ├→ FFmpeg → 1080×1920 mp4 → 抖音
本地 BGM 库                         ┘
```

---

## 当前进度（最近更新：2026-06-05）

| 里程碑 | 状态 | 备注 |
|---|---|---|
| **M0 项目骨架** | ✅ 完成 | commit `64b536b`，已 push 到 GitHub |
| **M1 文案生成**（`src/content.py`）| ✅ 完成 | DeepSeek API 直连，已有 .env key |
| **M2 TTS**（`src/tts.py`）| ✅ 完成 | edge-tts → mp3+SRT，句子级字幕 |
| **M3 图库**（`src/images.py`）| ✅ 完成 | Pexels API 竖屏图缓存 |
| **M4 BGM**（`src/music.py`）| ✅ 完成 | 本地随机选曲，库空时返回 None |
| **M5 视频合成**（`src/video.py`）| ✅ 完成 | Ken Burns + 字幕烧录 + 混音，已验证出片 |
| **M6 端到端**（`src/pipeline.py`）| ⏭️ 下次开工 | 一键串起 M1→M5 |
| M7 抖音上传 | 🚫 推迟 | 第一阶段手动上传 |

### 完整计划文件

`C:\Users\李帅\.claude\plans\declarative-sparking-kettle.md` — 含技术栈选型权衡、文件结构、验收方式。

---

## 下次开工第一步（M6）

`pipeline.py` 已预留 `main()` 入口。M6 要把 M1–M5 串起来：

1. `content.generate()` → 文案 + 关键词
2. `tts.generate(text)` → mp3 + SRT
3. `images.fetch(keywords)` → 图片列表
4. `music.pick_one()` → BGM 路径（可选）
5. `video.compose(images, mp3, srt, bgm)` → 成片

验证：`uv run python -m src.pipeline` 生成 `output/YYYY-MM-DD_morning.mp4`。

---

## 技术栈（已敲定，未经用户同意不要换）

| 模块 | 选型 |
|---|---|
| 包管理 | **uv** 0.11.17 |
| Python | 3.12.13（已锁） |
| 文案 | **DeepSeek API**（`deepseek-chat`，httpx 直连，`.env` 管 key）|
| TTS | **edge-tts**（免费，`zh-CN-XiaoxiaoNeural`）|
| 图库 | **Pexels API** |
| BGM | 本地 `assets/music/` 库（gitignored） |
| 视频合成 | **FFmpeg 8.1.1** via `subprocess`（不用 `ffmpeg-python`）|
| 远程仓库 | GitHub: https://github.com/hanser-05-V/AiManSuiVideo.git |

### 不要做的事
- ❌ 不要引入 ComfyUI / Dify / n8n
- ❌ 不要在 MVP 用 AI 生图（先 Pexels 走通流程）
- ❌ 不要做数字人 / 口型同步
- ❌ 不要做多平台分发
- ❌ 不要自动 commit / push（规则 E3/E4，用户必须明说）

---

## 协作规则速查

详见 `C:\Users\李帅\.claude\projects\E-----Ai---Ai-----\memory\feedback_workflow_rules.md`。关键点：

| 编号 | 规则摘要 |
|---|---|
| A1/A2/A3 | 中文回复（代码英文）/精简要点/关键节点一句话报告 |
| B1/B2 | 复杂任务（>3 步）先用 Plan 模式 + ExitPlanMode |
| B3 | 选型分歧列 2–3 方案权衡 |
| B4 | 卡点立刻停 + 给选项 |
| C1 | 改现有文件/重命名/删除 → AskUserQuestion 给 2–4 选项 |
| C2 | 不可逆操作（rm/force push/drop）→ 文字 yes 确认 |
| C3 | 新建文件 → 告知后直建 |
| C4 | 装新依赖 → 必须先问包名+用途 |
| E1–E4 | git + GitHub / 中文 commit + 前缀 / 绝不自动 commit / 绝不自动 push |

---

## 环境就绪情况

| 项 | 状态 |
|---|---|
| FFmpeg | 8.1.1 ✓ |
| uv | 0.11.17 ✓ |
| Python | 3.12.13（uv 管） ✓ |
| Git | 已 init，远程 `origin` 已接 ✓ |
| Git 代理 | `http.proxy=https.proxy=http://127.0.0.1:7890`，`http.sslBackend=schannel` ✓ |
| DeepSeek API key | ✅ 已配置 `.env` |
| Pexels API key | ✅ 已配置 `.env` |
| 中文字体 | ⚠️ 回退到系统 simhei.ttf，`assets/fonts/` 仍空 |
| BGM | ❌ `assets/music/` 空，需放 5-10 首治愈系 |

---

## 已踩过的坑（避免重蹈）

- Git for Windows 走 Clash 代理时 OpenSSL 报 TLS error → 用 `http.sslBackend=schannel`（详情见 memory `reference_git_proxy_schannel.md`）
- uv 跨盘 hardlink 警告无害（C: cache → E: project）；想消可设 `UV_LINK_MODE=copy`
- `[tool.uv].dev-dependencies` 已废弃 → 用 `[dependency-groups]`

---

## 快速命令

```bash
# 同步依赖
uv sync

# 运行入口（M6 之后真用）
uv run python -m src.pipeline

# 单独跑文案模块（M1 之后）
uv run python -m src.content

# 提交（用户明说才执行）
git add <files>
git commit -m "feat: ..."

# 推送（用户明说才执行）
git push
```
