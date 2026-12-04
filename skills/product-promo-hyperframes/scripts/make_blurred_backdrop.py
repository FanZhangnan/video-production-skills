#!/usr/bin/env python3
"""Pre-generate a smooth optical Gaussian-blurred backdrop image for a
HyperFrames progressive frosted-gradient-glass Hero Logo outro.
Pre-blurring avoids CSS filter lint warnings and renders 10x faster.

Usage:
  python3 make_blurred_backdrop.py --input dashboard-real.jpg --radius 22 --output dashboard-blurred.jpg
"""
from pathlib import Path
import argparse
from PIL import Image, ImageFilter


def main():
    parser = argparse.ArgumentParser(description="Create optical Gaussian-blurred backdrop for frosted glass outro.")
    parser.add_argument("--input", required=True, help="Sharp product screenshot or hero image")
    parser.add_argument("--radius", type=float, default=22.0, help="Gaussian blur radius (default: 22)")
    parser.add_argument("--output", required=True, help="Output blurred JPEG/PNG path")
    args = parser.parse_args()

    im = Image.open(args.input).convert("RGB")
    blurred = im.filter(ImageFilter.GaussianBlur(radius=args.radius))
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    blurred.save(out_path, quality=92)
    print(f"Saved blurred backdrop: {out_path} ({blurred.size[0]}x{blurred.size[1]}, radius={args.radius})")


if __name__ == "__main__":
    main()
