#!/usr/bin/env python3
"""Extract a crisp transparent RGBA logo PNG from a website screenshot or
uniform-background image using corner-sampled color keying and un-premultiplication.

Usage:
  python3 extract_logo.py --input website.jpg --crop 18,36,186,92 --output logo_transparent.png
"""
from pathlib import Path
import argparse
import numpy as np
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description="Extract transparent logo PNG from a uniform-background image.")
    parser.add_argument("--input", required=True, help="Source image path (e.g. website screenshot or logo card)")
    parser.add_argument("--crop", default="", help="Optional crop box x0,y0,x1,y1 in pixels")
    parser.add_argument("--upscale", type=int, default=3, help="Lanczos upscale factor before keying (default: 3)")
    parser.add_argument("--threshold-low", type=float, default=18.0, help="Color distance below which alpha=0")
    parser.add_argument("--threshold-high", type=float, default=76.0, help="Color distance above which alpha=1")
    parser.add_argument("--output", required=True, help="Output transparent PNG path")
    args = parser.parse_args()

    im = Image.open(args.input).convert("RGB")
    if args.crop:
        x0, y0, x1, y1 = [int(v.strip()) for v in args.crop.split(",")]
        im = im.crop((x0, y0, x1, y1))

    if args.upscale > 1:
        im = im.resize((im.width * args.upscale, im.height * args.upscale), Image.Resampling.LANCZOS)

    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape
    m = max(4, min(8, h // 8, w // 8))
    corners = np.concatenate([
        arr[:m, :m].reshape(-1, 3),
        arr[:m, -m:].reshape(-1, 3),
        arr[-m:, :m].reshape(-1, 3),
        arr[-m:, -m:].reshape(-1, 3),
    ], axis=0)
    bg = np.median(corners, axis=0)

    diff = arr - bg[None, None, :]
    dist = np.sqrt(np.sum(diff * diff, axis=2))
    span = max(1.0, args.threshold_high - args.threshold_low)
    alpha = np.clip((dist - args.threshold_low) / span, 0.0, 1.0)
    alpha = np.power(alpha, 0.85)

    # Un-premultiply foreground against sampled background to prevent light halos
    fg = np.zeros_like(arr)
    mask = alpha > 0.02
    a3 = np.maximum(alpha[:, :, None], 0.08)
    fg[mask] = np.clip(((arr - bg[None, None, :] * (1.0 - a3)) / a3)[mask], 0.0, 255.0)

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, :3] = fg.astype(np.uint8)
    rgba[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)

    logo = Image.fromarray(rgba, mode="RGBA")
    bbox = logo.getbbox()
    if bbox:
        logo = logo.crop(bbox)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    logo.save(out_path)
    print(f"Saved transparent logo: {out_path} ({logo.size[0]}x{logo.size[1]})")


if __name__ == "__main__":
    main()
