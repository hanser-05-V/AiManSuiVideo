"""BGM 选曲模块。

从本地 assets/music/ 库中随机选一首 BGM，返回路径和时长。
可独立运行：uv run python -m src.music
"""

import argparse
import json
import random
import subprocess
from pathlib import Path

_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"
_SUPPORTED = {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg"}


def list_music(music_dir: str | Path) -> list[Path]:
    music_dir = Path(music_dir)
    if not music_dir.is_dir():
        return []
    files = []
    for f in music_dir.iterdir():
        if f.suffix.lower() in _SUPPORTED:
            files.append(f)
    return sorted(files)


def get_duration(filepath: str | Path) -> float:
    """用 FFprobe 获取音频时长（秒）"""
    result = subprocess.run(
        [
            "ffprobe", "-v", "quiet",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(filepath),
        ],
        capture_output=True, text=True,
    )
    return float(result.stdout.strip())


def pick_one(music_dir: str | Path | None = None) -> dict | None:
    if music_dir is None:
        import yaml

        with open(_CONFIG_PATH, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        music_dir = cfg.get("paths", {}).get("music_dir", "assets/music")

    files = list_music(music_dir)
    if not files:
        return None

    chosen = random.choice(files)
    duration = get_duration(chosen)
    return {
        "path": str(chosen),
        "filename": chosen.name,
        "duration_s": round(duration, 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="随机选一首 BGM")
    parser.add_argument("--dir", default=None, help="音乐目录路径")
    parser.add_argument("--list", action="store_true", help="列出所有曲目")
    args = parser.parse_args()

    music_dir = args.dir or None

    if args.list:
        files = list_music(music_dir or "assets/music")
        if not files:
            print("BGM 库为空，请将 mp3/wav 文件放入 assets/music/")
            return
        for f in files:
            dur = get_duration(f)
            print(f"  {f.name}  ({dur:.1f}s)")
        print(f"\n共 {len(files)} 首")
        return

    result = pick_one(music_dir)
    if result is None:
        print("BGM 库为空！请将治愈系音乐文件放入 assets/music/")
        return
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
