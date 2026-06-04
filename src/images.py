"""图库拉取模块。

按关键词从 Pexels API 拉取竖屏图，缓存到 cache/images/。
可独立运行：uv run python -m src.images
"""

import argparse
import asyncio
import json
import os
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv

load_dotenv()

_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"
PEXELS_SEARCH_URL = "https://api.pexels.com/v1/search"


def load_config() -> dict:
    with open(_CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


async def fetch(
    keywords: list[str],
    cfg: dict | None = None,
    cache_dir: str | None = None,
) -> list[dict]:
    if cfg is None:
        cfg = load_config()
    img_cfg = cfg.get("images", {})
    count = img_cfg.get("count", 4)
    orientation = img_cfg.get("orientation", "portrait")
    if cache_dir is None:
        cache_dir = cfg.get("paths", {}).get("cache_dir", "cache")

    api_key = os.environ.get("PEXELS_API_KEY")
    if not api_key:
        raise RuntimeError("未设置 PEXELS_API_KEY，请在 .env 文件中配置")

    cache_path = Path(cache_dir) / "images"
    cache_path.mkdir(parents=True, exist_ok=True)

    photos = []
    client = httpx.AsyncClient(timeout=30)

    # 对每个关键词各拉几张
    per_query = max(1, count // len(keywords)) if keywords else count
    for kw in keywords:
        if len(photos) >= count:
            break
        resp = await client.get(
            PEXELS_SEARCH_URL,
            headers={"Authorization": api_key},
            params={
                "query": kw,
                "per_page": per_query,
                "orientation": orientation,
                "size": "large",
            },
        )
        resp.raise_for_status()
        data = resp.json()
        for photo in data.get("photos", []):
            photos.append({
                "id": photo["id"],
                "url": photo["src"]["portrait"],
                "original": photo["src"]["original"],
                "photographer": photo["photographer"],
                "avg_color": photo.get("avg_color", "#000000"),
            })

    await client.aclose()

    # 下载并缓存
    results = []
    client = httpx.AsyncClient(timeout=60)
    for i, photo in enumerate(photos[:count]):
        ext = os.path.splitext(photo["url"].split("?")[0])[1] or ".jpg"
        filename = f"img_{i + 1:02d}{ext}"
        filepath = cache_path / filename
        resp = await client.get(photo["url"])
        resp.raise_for_status()
        filepath.write_bytes(resp.content)
        results.append({
            "path": str(filepath),
            "photographer": photo["photographer"],
            "avg_color": photo["avg_color"],
        })

    await client.aclose()
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="拉取 Pexels 竖屏图")
    parser.add_argument("keywords", nargs="*", help="搜索关键词")
    args = parser.parse_args()

    cfg = load_config()
    if args.keywords:
        keywords = list(args.keywords)
    else:
        # 尝试调 content 取关键词
        from src.content import generate as gen_text

        result = gen_text()
        keywords = result["keywords"]
        print(f"关键词: {keywords}")

    photos = asyncio.run(fetch(keywords, cfg))
    print(json.dumps(photos, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
