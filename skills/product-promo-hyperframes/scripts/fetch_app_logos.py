#!/usr/bin/env python3
"""Fetch real official 512x512 App Store logos for popular Chinese & global apps
(e.g. 小红书, 抖音, 美团, 大众点评, 微信, B站, 快手, or any iTunes search query)
so product promo videos NEVER fall back to plain text pills for third-party apps.

Usage:
  python3 fetch_app_logos.py --apps xhs douyin --out-dir ./hf-project/assets/images
  python3 fetch_app_logos.py --search "瑞幸咖啡" --out-name luckin-logo.jpg --out-dir ./assets/images
"""
from pathlib import Path
import argparse
import json
import urllib.parse
import urllib.request

KNOWN_APPS = {
    "xhs": ("741292507", "xhs-logo.jpg"),
    "xiaohongshu": ("741292507", "xhs-logo.jpg"),
    "小红书": ("741292507", "xhs-logo.jpg"),
    "douyin": ("1142110895", "douyin-logo.jpg"),
    "抖音": ("1142110895", "douyin-logo.jpg"),
    "meituan": ("423084029", "meituan-logo.jpg"),
    "美团": ("423084029", "meituan-logo.jpg"),
    "dianping": ("351091731", "dianping-logo.jpg"),
    "大众点评": ("351091731", "dianping-logo.jpg"),
    "wechat": ("414478124", "wechat-logo.jpg"),
    "微信": ("414478124", "wechat-logo.jpg"),
    "bilibili": ("736536022", "bilibili-logo.jpg"),
    "b站": ("736536022", "bilibili-logo.jpg"),
    "kuaishou": ("440948110", "kuaishou-logo.jpg"),
    "快手": ("440948110", "kuaishou-logo.jpg"),
    "taobao": ("387682726", "taobao-logo.jpg"),
    "淘宝": ("387682726", "taobao-logo.jpg"),
}


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download_icon(artwork_url: str, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(artwork_url, out_path)
    print(f"Saved official app logo: {out_path} ({out_path.stat().st_size // 1024} KB)")


def main():
    parser = argparse.ArgumentParser(description="Download official 512x512 App Store logos.")
    parser.add_argument("--apps", nargs="*", default=[], help="Known app keys (xhs, douyin, meituan, dianping, wechat, bilibili, kuaishou, taobao)")
    parser.add_argument("--search", default="", help="Optional custom iTunes CN app search term")
    parser.add_argument("--out-name", default="app-logo.jpg", help="Output filename when using --search")
    parser.add_argument("--out-dir", required=True, help="Output directory (e.g. hf-project/assets/images)")
    args = parser.parse_args()

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    for key in args.apps:
        k = key.lower().strip()
        if k not in KNOWN_APPS:
            raise ValueError(f"Unknown app key '{key}'. Known: {sorted(set(KNOWN_APPS.keys()))}. Or use --search.")
        app_id, fname = KNOWN_APPS[k]
        data = fetch_json(f"https://itunes.apple.com/cn/lookup?id={app_id}")
        results = data.get("results") or []
        if not results:
            raise RuntimeError(f"No App Store result for {key} (id={app_id})")
        download_icon(results[0]["artworkUrl512"], out_dir / fname)

    if args.search:
        q = urllib.parse.quote(args.search)
        data = fetch_json(f"https://itunes.apple.com/search?term={q}&country=cn&entity=software&limit=1")
        results = data.get("results") or []
        if not results:
            raise RuntimeError(f"No App Store search result for '{args.search}'")
        download_icon(results[0]["artworkUrl512"], out_dir / args.out_name)


if __name__ == "__main__":
    main()
