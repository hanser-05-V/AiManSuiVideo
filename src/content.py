"""早安文案生成模块。

从 config.yaml 读取风格配置，调 DeepSeek API 生成今日早安金句 + 关键词。
可独立运行：uv run python -m src.content
"""

import json
import os
from datetime import date
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv

load_dotenv()

_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"

DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-chat"


def load_config() -> dict:
    with open(_CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def today_prompt(style: str, length: int) -> str:
    today = date.today()
    return (
        f"今天是 {today.year}年{today.month}月{today.day}日，{today.strftime('%A')}。\n"
        f"生成一条中文早安金句。风格：{style}。\n"
        f"要求：\n"
        f"1. 全文 {length} 字左右，一句话，不要标题\n"
        f"2. 温暖正向，不堆砌辞藻\n"
        f"3. 末尾输出 3-5 个英文关键词（用于配图搜索），用逗号分隔\n"
        f"4. 格式：第一行文案，第二行关键词"
    )


def parse_response(text: str) -> dict:
    lines = [l.strip() for l in text.strip().split("\n") if l.strip()]
    greeting = lines[0] if lines else "早安，今天也是美好的一天。"
    keywords = []
    if len(lines) > 1:
        raw = lines[-1].strip()
        if "," in raw or "，" in raw:
            keywords = [k.strip() for k in raw.replace("，", ",").split(",") if k.strip()]
    if not keywords:
        keywords = ["sunrise", "morning", "hope"]
    return {"text": greeting, "keywords": keywords}


def generate(cfg: dict | None = None) -> dict:
    if cfg is None:
        cfg = load_config()
    content_cfg = cfg.get("content", {})
    style = content_cfg.get("style", "温暖治愈，金句式")
    length = content_cfg.get("length_chars", 40)

    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError("未设置 DEEPSEEK_API_KEY，请在 .env 文件中配置")

    prompt = today_prompt(style, length)
    resp = httpx.post(
        f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": DEEPSEEK_MODEL,
            "max_tokens": 200,
            "temperature": 0.7,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    text = data["choices"][0]["message"]["content"]
    return parse_response(text)


def main() -> None:
    result = generate()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
