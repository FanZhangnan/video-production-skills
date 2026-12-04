#!/usr/bin/env python3
"""Stitch N silent product clips with smooth crossfades, optional subtle top-left
frosted-glass logo badge, progressive optical Gaussian-blur gradient frosted-glass
Hero Logo ending, and mux with a master audio track.

Usage:
  python3 compose_promo_video.py \
    --clips A.mp4 B.mp4 C.mp4 \
    --logo logo_transparent.png \
    --tagline "河北岗底 · 把山里的秋天，寄给你" \
    --audio audio/master_mix_final.wav \
    --output promo_final.mp4
"""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def find_bin(name: str, fallbacks: list[str]) -> str:
    found = shutil.which(name)
    if found:
        return found
    for fb in fallbacks:
        p = os.path.expanduser(fb)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"Required binary '{name}' not found")


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if x <= edge0:
        return 0.0
    if x >= edge1:
        return 1.0
    t = (x - edge0) / (edge1 - edge0)
    return t * t * (3.0 - 2.0 * t)


def probe_clip(ffprobe: str, path: Path) -> tuple[int, int, float]:
    out = subprocess.check_output([
        ffprobe, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ], text=True).strip().splitlines()
    return int(out[0]), int(out[1]), float(out[2])


def scale_alpha(img: Image.Image, factor: float) -> Image.Image:
    if factor >= 0.999:
        return img
    out = img.copy()
    a = out.getchannel("A").point(lambda v: int(round(v * factor)))
    out.putalpha(a)
    return out


def build_base_xfade(ffmpeg: str, clips: list[Path], durations: list[float], w: int, h: int, fps: int, xfade: float, end_hold: float, base_mp4: Path) -> float:
    inputs = []
    for c in clips:
        inputs.extend(["-i", str(c)])

    filters = []
    for i in range(len(clips)):
        filters.append(
            f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
            f"settb=AVTB,fps={fps},format=yuv420p[v{i}]"
        )

    prev = "v0"
    cur_dur = durations[0]
    for i in range(1, len(clips)):
        offset = max(0.0, cur_dur - xfade)
        nxt = f"vx{i}"
        filters.append(f"[{prev}][v{i}]xfade=transition=fade:duration={xfade:.3f}:offset={offset:.3f}[{nxt}]")
        prev = nxt
        cur_dur = offset + durations[i]

    total_dur = cur_dur + end_hold
    if end_hold > 0:
        filters.append(f"[{prev}]tpad=stop_mode=clone:stop_duration={end_hold:.3f},trim=duration={total_dur:.3f},setpts=PTS-STARTPTS[vout]")
    else:
        filters.append(f"[{prev}]setpts=PTS-STARTPTS[vout]")

    cmd = [
        ffmpeg, "-y", *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[vout]",
        "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-an", str(base_mp4), "-loglevel", "error"
    ]
    subprocess.run(cmd, check=True)
    return total_dur


def make_glass_assets(w: int, h: int, logo_rgba: Image.Image, tagline: str, font_path: str):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = (xx - w * 0.5) / (w * 0.5)
    yn = (yy - h * 0.5) / (h * 0.5)

    radial = np.sqrt((xn * 0.72) ** 2 + (yn * 1.05) ** 2)
    center_weight = np.clip(1.0 - radial * 0.55, 0.0, 1.0)
    vert_band = np.exp(-((yn * 1.25) ** 2))
    glass_alpha = np.clip(0.24 + 0.44 * center_weight + 0.10 * vert_band, 0.0, 0.76)

    diag = np.exp(-(((xn * 0.65 + yn * 0.85) + 0.15) ** 2) / 0.16)
    sheen = diag * 0.14
    rng = np.random.default_rng(20261203)
    grain = rng.normal(0.0, 3.2, size=(h, w, 1)).astype(np.float32)

    glass_rgb = np.zeros((h, w, 3), dtype=np.float32)
    glass_rgb[:, :, 0] = 250.0 + sheen * 5.0
    glass_rgb[:, :, 1] = 246.0 + sheen * 9.0
    glass_rgb[:, :, 2] = 239.0 + sheen * 16.0
    glass_rgb = np.clip(glass_rgb + grain, 0.0, 255.0)

    scale = w / 1280.0
    card_w, card_h = int(680 * scale), int(270 * scale)
    cx0, cy0 = (w - card_w) // 2, (h - card_h) // 2
    radius = int(28 * scale)

    card_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        [cx0, cy0 + int(8 * scale), cx0 + card_w, cy0 + card_h + int(8 * scale)],
        radius=radius, fill=(60, 42, 30, 38),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=int(22 * scale)))
    card_layer = Image.alpha_composite(card_layer, shadow)
    cdraw = ImageDraw.Draw(card_layer)
    cdraw.rounded_rectangle(
        [cx0, cy0, cx0 + card_w, cy0 + card_h],
        radius=radius, fill=(252, 249, 244, 155), outline=(255, 255, 255, 195), width=max(1, int(2 * scale)),
    )
    cdraw.line(
        [(cx0 + int(36 * scale), cy0 + int(2 * scale)), (cx0 + card_w - int(36 * scale), cy0 + int(2 * scale))],
        fill=(255, 255, 255, 220), width=max(1, int(2 * scale)),
    )

    hero_w = int(400 * scale)
    hero_h = int(round(logo_rgba.height * (hero_w / logo_rgba.width)))
    if hero_h > int(120 * scale):
        hero_h = int(120 * scale)
        hero_w = int(round(logo_rgba.width * (hero_h / logo_rgba.height)))
    hero_logo = logo_rgba.resize((hero_w, hero_h), Image.Resampling.LANCZOS)
    hero_y = cy0 + (int(140 * scale) - hero_h) // 2 + int(22 * scale) if tagline else cy0 + (card_h - hero_h) // 2

    tag_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if tagline:
        tdraw = ImageDraw.Draw(tag_layer)
        line_y = cy0 + int(188 * scale)
        tdraw.line(
            [(w // 2 - int(34 * scale), line_y), (w // 2 + int(34 * scale), line_y)],
            fill=(169, 66, 43, 145), width=max(1, int(2 * scale)),
        )
        font = ImageFont.truetype(font_path, max(14, int(20 * scale)))
        tracked = " ".join(list(tagline)) if " " not in tagline else tagline
        tb = tdraw.textbbox((0, 0), tracked, font=font)
        tw = tb[2] - tb[0]
        tdraw.text(((w - tw) // 2, line_y + int(18 * scale)), tracked, font=font, fill=(72, 48, 36, 235))

    mini_w = int(122 * scale)
    mini_h = int(round(logo_rgba.height * (mini_w / logo_rgba.width)))
    mini_logo = logo_rgba.resize((mini_w, mini_h), Image.Resampling.LANCZOS)
    pad_x, pad_y = int(14 * scale), int(8 * scale)
    pill_w, pill_h = mini_w + pad_x * 2, mini_h + pad_y * 2
    pill = Image.new("RGBA", (pill_w, pill_h), (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle(
        [0, 0, pill_w - 1, pill_h - 1],
        radius=pill_h // 2, fill=(250, 247, 242, 185), outline=(255, 255, 255, 190), width=1,
    )
    pill.alpha_composite(mini_logo, (pad_x, pad_y))

    return {
        "glass_rgb": glass_rgb,
        "glass_alpha": glass_alpha,
        "card_layer": card_layer,
        "hero_logo": hero_logo,
        "hero_pos": ((w - hero_w) // 2, hero_y),
        "tag_layer": tag_layer,
        "mini_pill": pill,
        "mini_pos": (int(24 * scale), int(22 * scale)),
    }


def main():
    parser = argparse.ArgumentParser(description="Compose product promo video with frosted gradient glass Logo ending.")
    parser.add_argument("--clips", nargs="+", required=True, help="Ordered list of input video clips")
    parser.add_argument("--logo", required=True, help="Transparent RGBA logo PNG path")
    parser.add_argument("--output", required=True, help="Final output MP4 path")
    parser.add_argument("--audio", default="", help="Optional master audio WAV/MP3 path to mux")
    parser.add_argument("--tagline", default="", help="Optional subtle tagline beneath the ending Logo")
    parser.add_argument("--font", default="/System/Library/Fonts/STHeiti Light.ttc", help="Font path for tagline")
    parser.add_argument("--fps", type=int, default=24, help="Output framerate (default: 24)")
    parser.add_argument("--xfade", type=float, default=0.8, help="Crossfade duration between clips (default: 0.8s)")
    parser.add_argument("--end-hold", type=float, default=2.1, help="Extra hold seconds on final frame for Logo ending (default: 2.1s)")
    parser.add_argument("--glass-start", type=float, default=-1.0, help="Timestamp when frosted-glass blur starts (default: total - 5.7s)")
    parser.add_argument("--blur-radius", type=float, default=24.0, help="Max Gaussian blur radius behind frosted glass (default: 24)")
    parser.add_argument("--no-corner-badge", action="store_true", help="Disable top-left subtle frosted logo badge during main footage")
    args = parser.parse_args()

    ffmpeg = find_bin("ffmpeg", ["/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"])
    ffprobe = find_bin("ffprobe", ["/opt/homebrew/bin/ffprobe", "/usr/local/bin/ffprobe"])

    clips = [Path(c).resolve() for c in args.clips]
    w, h, _ = probe_clip(ffprobe, clips[0])
    durations = [probe_clip(ffprobe, c)[2] for c in clips]
    logo_rgba = Image.open(args.logo).convert("RGBA")
    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        base_mp4 = Path(td) / "base.mp4"
        total_dur = build_base_xfade(ffmpeg, clips, durations, w, h, args.fps, args.xfade, args.end_hold, base_mp4)
        glass_start = args.glass_start if args.glass_start >= 0 else max(0.0, total_dur - 5.7)
        fade_out_start = max(glass_start + 2.5, total_dur - 0.9)

        assets = make_glass_assets(w, h, logo_rgba, args.tagline, args.font)
        glass_rgb = assets["glass_rgb"]
        glass_alpha = assets["glass_alpha"]
        card_layer = assets["card_layer"]
        hero_logo = assets["hero_logo"]
        hx, hy = assets["hero_pos"]
        tag_layer = assets["tag_layer"]
        mini_pill = assets["mini_pill"]
        mx, my = assets["mini_pos"]

        decoder = subprocess.Popen(
            [ffmpeg, "-i", str(base_mp4), "-f", "rawvideo", "-pix_fmt", "rgb24", "-v", "error", "-"],
            stdout=subprocess.PIPE,
        )

        enc_cmd = [
            ffmpeg, "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(args.fps), "-i", "-",
        ]
        if args.audio:
            enc_cmd.extend([
                "-i", str(Path(args.audio).resolve()),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest",
            ])
        else:
            enc_cmd.extend(["-map", "0:v:0", "-an"])

        enc_cmd.extend([
            "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-colorspace", "smpte170m",
            "-movflags", "+faststart", str(out_path), "-loglevel", "error",
        ])
        encoder = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE)

        frame_bytes = w * h * 3
        idx = 0
        while True:
            raw = decoder.stdout.read(frame_bytes)
            if len(raw) < frame_bytes:
                break
            t = idx / args.fps
            img = Image.fromarray(np.frombuffer(raw, dtype=np.uint8).reshape((h, w, 3)), mode="RGB")

            if t < 0.45:
                p_in = smoothstep(0.0, 0.45, t)
                img = Image.fromarray((np.asarray(img, dtype=np.float32) * p_in).astype(np.uint8), mode="RGB")

            if (not args.no_corner_badge) and (0.8 <= t <= glass_start):
                p_mini = smoothstep(0.8, 1.4, t) * (1.0 - smoothstep(glass_start - 0.6, glass_start, t))
                if p_mini > 0.01:
                    pw, ph = mini_pill.size
                    roi = img.crop((mx, my, mx + pw, my + ph)).filter(ImageFilter.GaussianBlur(radius=6)).convert("RGBA")
                    pill_scaled = scale_alpha(mini_pill, p_mini)
                    roi = Image.alpha_composite(roi, pill_scaled)
                    mask_a = pill_scaled.getchannel("A").point(lambda v: min(255, int(v * 1.4)))
                    img.paste(roi.convert("RGB"), (mx, my), mask_a)

            if t >= glass_start:
                p_blur = smoothstep(glass_start, glass_start + 1.7, t)
                p_logo = smoothstep(glass_start + 0.4, glass_start + 1.8, t)
                p_tag = smoothstep(glass_start + 1.0, glass_start + 2.2, t)

                blur_r = args.blur_radius * p_blur
                if blur_r > 0.1:
                    img = img.filter(ImageFilter.GaussianBlur(radius=blur_r))

                bg_f = np.asarray(img, dtype=np.float32)
                a_veil = (glass_alpha * p_blur)[:, :, None]
                blended = bg_f * (1.0 - a_veil) + glass_rgb * a_veil
                comp = Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

                if p_blur > 0.02:
                    comp = Image.alpha_composite(comp, scale_alpha(card_layer, p_blur))
                if p_logo > 0.01:
                    y_off = int(round((1.0 - p_logo) * 16.0))
                    comp.alpha_composite(scale_alpha(hero_logo, p_logo), (hx, hy + y_off))
                if args.tagline and p_tag > 0.01:
                    comp = Image.alpha_composite(comp, scale_alpha(tag_layer, p_tag))

                img = comp.convert("RGB")

            if t >= fade_out_start:
                p_out = 1.0 - smoothstep(fade_out_start, total_dur, t)
                dark = np.array([18.0, 17.0, 16.0], dtype=np.float32)
                arr = np.asarray(img, dtype=np.float32) * p_out + dark * (1.0 - p_out)
                img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

            encoder.stdin.write(img.tobytes())
            idx += 1

        decoder.stdout.close()
        decoder.wait()
        encoder.stdin.close()
        encoder.wait()
        if encoder.returncode != 0:
            raise RuntimeError(f"ffmpeg encoder failed with code {encoder.returncode}")

    print(f"Rendered final promo ({idx} frames, {total_dur:.2f}s): {out_path}")


if __name__ == "__main__":
    main()
