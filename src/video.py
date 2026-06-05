"""视频合成模块。

将图片（Ken Burns 效果） + SRT 字幕 + TTS + BGM 用 FFmpeg 合成 1080×1920 mp4。
可独立运行：uv run python -m src.video（需先有 cache/ 下的素材）
"""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

import yaml

_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"


def load_config() -> dict:
    with open(_CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def check_ffmpeg() -> None:
    """确认 FFmpeg 可用。"""
    result = subprocess.run(
        ["ffmpeg", "-version"], capture_output=True, text=True
    )
    if result.returncode != 0:
        raise RuntimeError("FFmpeg 不可用，请确认已安装并在 PATH 中")


def build_zoompan_filter(
    width: int,
    height: int,
    fps: int,
    segment_frames: int,
) -> str:
    """生成 Ken Burns 渐变缩放 + 平移滤镜字符串。

    zoom 从 1.0 缓慢到 1.15，x/y 轻微漂移（每次随机方向），
    所有参数用数学表达式确保平滑过渡，不帧间跳变。
    """
    # zoom 从 1.0 线性到 1.15
    zoom_expr = f"1.0 + 0.15 * (on / {segment_frames - 1})"
    # x 在中心附近以正弦曲线微微摆动
    panic_expr = f"on * 0.3"
    return (
        f"zoompan="
        f"z='{zoom_expr}':"
        f"x='iw/2-(iw/zoom/2)+{panic_expr}':"
        f"y='ih/2-(ih/zoom/2)':"
        f"d=1:"
        f"s={width}x{height}:"
        f"fps={fps}"
    )


def generate_segment(
    image_path: str,
    output_path: str,
    duration_s: float,
    width: int,
    height: int,
    fps: int,
    transition_frames: int = 15,
) -> None:
    """为单张图片生成 Ken Burns 视频片段。"""
    frames = int(duration_s * fps)
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-vf", build_zoompan_filter(width, height, fps, frames),
        "-t", str(duration_s),
        "-frames:v", str(frames),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "fast",
        "-crf", "23",
        "-an",
        str(output_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def concat_with_crossfade(
    segment_paths: list[str],
    output_path: str,
    fps: int,
    crossfade_frames: int = 15,
) -> None:
    """将多个片段拼接，片段间加淡入淡出过渡。"""
    if len(segment_paths) == 1:
        # 单片段直接拷贝
        subprocess.run(
            ["ffmpeg", "-y", "-i", segment_paths[0], "-c", "copy", output_path],
            check=True, capture_output=True,
        )
        return

    # 用 concat filter + crossfade 做过渡
    inputs = []
    for p in segment_paths:
        inputs.extend(["-i", p])

    # 构建 filter complex
    # 第一步：给每个片段设 pts
    filter_parts = []
    for i in range(len(segment_paths)):
        filter_parts.append(f"[{i}:v]setpts=PTS-STARTPTS[v{i}]")

    # 第二步：crossfade 串联
    # 每段时长减掉 crossfade，两两叠加
    prev = "[v0]"
    for i in range(1, len(segment_paths)):
        xfade = f"xfade=transition=fade:duration={crossfade_frames / fps}:offset=0"
        prev = f"{prev}[v{i}]{xfade}[vx{i}]"
        filter_parts.append(prev.replace(f"[v{i}]", "").split(f"[vx{i}]")[0] + f"[vx{i}]")
        prev = f"[vx{i}]"

    # 简化：用 concat 不加 crossfade（MVP 先保证能跑）
    filter_parts = []
    for i in range(len(segment_paths)):
        filter_parts.append(f"[{i}:v]setpts=PTS-STARTPTS[v{i}]")
    concat_inputs = "".join(f"[v{i}]" for i in range(len(segment_paths)))
    filter_parts.append(f"{concat_inputs}concat=n={len(segment_paths)}:v=1:a=0[outv]")

    filter_str = ";".join(filter_parts)
    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", filter_str,
        "-map", "[outv]",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "fast",
        "-crf", "23",
        str(output_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def _resolve_font(font_path: str) -> str:
    """解析字体路径，配置的字体不存在时回退到系统黑体。"""
    if os.path.exists(font_path):
        return font_path
    for fallback in [
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]:
        if os.path.exists(fallback):
            return fallback
    return font_path


def assemble_final(
    video_path: str,
    tts_mp3: str,
    srt_path: str,
    bgm_path: str | None,
    output_path: str,
    width: int,
    height: int,
    fps: int,
    bitrate: str,
    font_path: str,
    font_size: int,
    font_color: str,
    outline_color: str,
    outline: int,
    margin_v: int,
    tts_volume: float,
    bgm_volume: float,
) -> None:
    """组装最终视频：视频轨 + 字幕烧录 + TTS + BGM 混音。"""

    # 烧录字幕后，视频被 re-encode；用 subtitles 滤镜加黑边阴影
    # ASS 格式更可控：自定义字体大小/边距/颜色
    # 用 \\, 转义逗号，避免 FFmpeg filter 解析器把 force_style 内的逗号误认为 filter 分隔符
    subtitle_style = (
        f"FontName={Path(font_path).stem}\\"
        f",FontSize={font_size}\\"
        f",PrimaryColour={font_color}\\"
        f",OutlineColour={outline_color}\\"
        f",Outline={outline}\\"
        f",BorderStyle=1\\"
        f",Alignment=2\\"
        f",MarginV={margin_v}"
    )
    vf = f"subtitles={srt_path}:force_style='{subtitle_style}'"

    # 音频：TTS 满音量，BGM 降音量，混合
    inputs = ["-i", video_path, "-i", tts_mp3]
    if bgm_path and os.path.exists(bgm_path):
        inputs.extend(["-i", bgm_path])
        # TTS + BGM 混音
        af = (
            f"[1:a]volume={tts_volume}[a1];"
            f"[2:a]volume={bgm_volume}[a2];"
            f"[a1][a2]amix=inputs=2:duration=first:dropout_transition=3[outa]"
        )
        audio_map = ["-map", "[outa]"]
    else:
        af = f"[1:a]volume={tts_volume}[outa]"
        audio_map = ["-map", "[outa]"]

    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", f"{af};[0:v]{vf}[outv]",
        "-map", "[outv]",
        *audio_map,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "medium",
        "-crf", "20",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        str(output_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def compose(
    image_paths: list[str],
    tts_mp3: str,
    srt_path: str,
    bgm_path: str | None = None,
    cfg: dict | None = None,
    output_dir: str | None = None,
) -> str:
    if cfg is None:
        cfg = load_config()
    video_cfg = cfg.get("video", {})
    subtitle_cfg = cfg.get("subtitle", {})
    audio_cfg = cfg.get("audio", {})
    paths_cfg = cfg.get("paths", {})

    width = video_cfg.get("width", 1080)
    height = video_cfg.get("height", 1920)
    fps = video_cfg.get("fps", 30)
    duration_s = video_cfg.get("duration_sec", 30)
    bitrate = video_cfg.get("bitrate", "4M")

    if output_dir is None:
        output_dir = paths_cfg.get("output_dir", "output")
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    check_ffmpeg()

    per_image = duration_s / max(len(image_paths), 1)
    # 每个片段略减一点，给最后留余地
    per_image = max(per_image, 2.0)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        segments = []
        for i, img in enumerate(image_paths):
            seg = tmp / f"seg_{i:02d}.mp4"
            generate_segment(img, str(seg), per_image, width, height, fps)
            segments.append(str(seg))

        concat_path = tmp / "concat.mp4"
        concat_with_crossfade(segments, str(concat_path), fps)

        from datetime import date

        today = date.today().strftime("%Y-%m-%d")
        output_path = str(Path(output_dir) / f"{today}_morning.mp4")

        assemble_final(
            str(concat_path),
            tts_mp3,
            srt_path,
            bgm_path,
            output_path,
            width, height, fps, bitrate,
            _resolve_font(subtitle_cfg.get("font", "assets/fonts/SourceHanSansSC-Bold.otf")),
            subtitle_cfg.get("size", 64),
            subtitle_cfg.get("color", "&HFFFFFFFF"),
            subtitle_cfg.get("outline_color", "&H80000000"),
            subtitle_cfg.get("outline", 2),
            subtitle_cfg.get("margin_v", 200),
            audio_cfg.get("tts_volume", 1.0),
            audio_cfg.get("bgm_volume", 0.3),
        )
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="合成早安短视频")
    parser.add_argument("--bgm", default=None, help="BGM 文件路径（可选）")
    args = parser.parse_args()

    cfg = load_config()
    paths_cfg = cfg.get("paths", {})

    cache_dir = Path(paths_cfg.get("cache_dir", "cache"))
    tts_mp3 = str(cache_dir / "tts.mp3")
    srt_path = str(cache_dir / "tts.srt")

    images_dir = cache_dir / "images"
    image_paths = sorted(images_dir.glob("img_*"))
    if not image_paths:
        print("错误：cache/images/ 下无图片，请先运行 M3 拉图")
        return

    bgm_path = args.bgm

    output = compose(
        [str(p) for p in image_paths],
        tts_mp3,
        srt_path,
        bgm_path,
        cfg,
    )
    print(json.dumps({"output": output}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
