"""TTS 语音合成模块。

用 edge-tts 将文案合成 mp3 + SRT 字幕，保存到 cache/。
可独立运行：uv run python -m src.tts "测试文案"
"""

import argparse
import asyncio
import json
from pathlib import Path

import yaml
from edge_tts import Communicate

_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"


def load_config() -> dict:
    with open(_CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def ticks_to_ms(ticks: int) -> int:
    """100 纳秒单位 → 毫秒"""
    return ticks // 10000


def ms_to_srt_time(ms: int) -> str:
    """毫秒 → SRT 时间戳 HH:MM:SS,mmm"""
    hours = ms // 3_600_000
    minutes = (ms % 3_600_000) // 60_000
    seconds = (ms % 60_000) // 1_000
    millis = ms % 1_000
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"


async def generate(
    text: str,
    cfg: dict | None = None,
    cache_dir: str | None = None,
) -> dict:
    if cfg is None:
        cfg = load_config()
    tts_cfg = cfg.get("tts", {})
    voice = tts_cfg.get("voice", "zh-CN-XiaoxiaoNeural")
    rate = tts_cfg.get("rate", "+0%")
    volume = tts_cfg.get("volume", "+0%")
    if cache_dir is None:
        cache_dir = cfg.get("paths", {}).get("cache_dir", "cache")

    cache_path = Path(cache_dir)
    cache_path.mkdir(parents=True, exist_ok=True)
    mp3_path = cache_path / "tts.mp3"
    srt_path = cache_path / "tts.srt"

    communicate = Communicate(text, voice, rate=rate, volume=volume)
    sentences = []
    async for chunk in communicate.stream():
        if chunk["type"] == "SentenceBoundary":
            sentences.append({
                "start_ms": ticks_to_ms(chunk["offset"]),
                "duration_ms": ticks_to_ms(chunk["duration"]),
                "text": chunk["text"],
            })
        elif chunk["type"] == "audio":
            # 最后一个 audio chunk 会关闭文件流，继续收集完所有 chunks
            pass

    # 重开一次流以保存音频（stream 只能消费一次）
    communicate2 = Communicate(text, voice, rate=rate, volume=volume)
    await communicate2.save(str(mp3_path))

    if not sentences:
        # 兜底：整句作为一个字幕
        total_ms = sentences[-1]["start_ms"] + sentences[-1]["duration_ms"] if sentences else 3000
        sentences = [{"start_ms": 0, "duration_ms": total_ms, "text": text}]

    with open(srt_path, "w", encoding="utf-8") as f:
        for i, s in enumerate(sentences, 1):
            start = ms_to_srt_time(s["start_ms"])
            end = ms_to_srt_time(s["start_ms"] + s["duration_ms"])
            f.write(f"{i}\n{start} --> {end}\n{s['text']}\n\n")

    duration_ms = sentences[-1]["start_ms"] + sentences[-1]["duration_ms"]
    return {
        "mp3": str(mp3_path),
        "srt": str(srt_path),
        "duration_ms": duration_ms,
        "duration_s": round(duration_ms / 1000, 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="生成 TTS 语音 + SRT 字幕")
    parser.add_argument("text", nargs="?", help="要合成的文案文本")
    args = parser.parse_args()

    if args.text:
        text = args.text
    else:
        from src.content import generate as gen_text

        result = gen_text()
        text = result["text"]
        print(f"文案: {text}")

    result = asyncio.run(generate(text))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
