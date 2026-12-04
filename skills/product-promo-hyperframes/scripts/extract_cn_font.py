#!/usr/bin/env python3
"""Extract and subset macOS Heiti SC Medium from STHeiti Medium.ttc into a tiny,
Chromium-safe single-face .ttf font for HyperFrames @font-face bundling.
(Chromium @font-face does NOT reliably parse multi-face .ttc collections,
causing silent fallback to Songti serif!)

Usage:
  python3 extract_cn_font.py --project ./hf-project --output ./hf-project/assets/fonts/BrandSans.ttf
"""
from pathlib import Path
import argparse
from fontTools.ttLib import TTCollection
from fontTools.subset import Options, Subsetter

BASE_CHARS = (
    "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    " !@#$%^&*()_+-=[]{}|;:,.<>/?~·—…「」¥✓▶◫⌕➤→，。！？：；、"
)


def main():
    parser = argparse.ArgumentParser(description="Extract subsetted Heiti SC Medium .ttf for HyperFrames.")
    parser.add_argument("--project", required=True, help="HyperFrames project dir to scan for HTML characters")
    parser.add_argument("--ttc", default="/System/Library/Fonts/STHeiti Medium.ttc", help="Source macOS .ttc path")
    parser.add_argument("--face-index", type=int, default=1, help="Face index inside .ttc (1 = Heiti SC Medium)")
    parser.add_argument("--output", required=True, help="Output .ttf path")
    args = parser.parse_args()

    proj = Path(args.project).resolve()
    chars = set(BASE_CHARS)
    for html in list(proj.glob("*.html")) + list((proj / "compositions").glob("*.html")):
        chars.update(html.read_text(encoding="utf-8"))

    ttc = TTCollection(args.ttc)
    font = ttc.fonts[args.face_index]
    opts = Options()
    opts.layout_features = ["*"]
    subsetter = Subsetter(options=opts)
    subsetter.populate(text="".join(chars))
    subsetter.subset(font)

    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    font.save(str(out_path))
    print(f"Saved subsetted Chinese sans-serif TTF: {out_path} ({out_path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
