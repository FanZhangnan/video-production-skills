---
name: product-promo-video
description: >-
  End-to-end production workflow for multi-shot product brand promo videos:
  Google Flow / I2V shot generation & frame-by-frame QA, lossless silent clip
  packaging, Mandarin neural voiceover (edge-tts) with polyphone verification,
  warm acoustic instrumental BGM with smooth envelope ducking (-16 LUFS),
  transparent logo extraction from a website or brand sheet, and final video
  compositing with smooth crossfades plus a progressive Gaussian-blur frosted
  gradient glass Hero Logo ending. Use when the user asks to create a product
  promo film, brand commercial, B-roll showcase, or add Chinese voiceover,
  warm BGM, and frosted-glass Logo end cards to product clips.
---

# Product Promo Video Production Workflow

A repeatable 6-stage pipeline for turning product start-frames / raw AI B-roll clips and brand assets into a broadcast-ready Chinese product promo film (plus clean standalone silent deliverables if needed).

## Prerequisites

- `ffmpeg` / `ffprobe` (macOS Homebrew: `/opt/homebrew/bin/ffmpeg`)
- `python3` with `numpy`, `scipy`, `Pillow`
- `uvx` (for zero-install `edge-tts` Mandarin neural voiceover)

---

## Stage 1: Shot Generation & Strict Frame-by-Frame QA

When generating or receiving multi-shot product B-roll (e.g., Origin/Opening -> Craft/Feature -> Gift Box/Product Closing):

1. Read [references/flow-prompting-and-qa.md](./references/flow-prompting-and-qa.md) before drafting video generation prompts.
2. Inspect **every** candidate `.mp4` with `read_file` and `ffprobe` before accepting it into the edit:
   - Reject any clip with item count changes, morphing, jump cuts, unintended text on blank tags, or corner artifacts (such as hallucinated camera rails).
   - Never silently use a defective clip; report the exact timestamp and defect and recommend the cleanest take.

---

## Stage 2: Lossless Silent Standalone Deliverables (Optional)

If the user also needs standalone silent B-roll clips for a client or editor:

```bash
ffmpeg -y -i "<raw_clip.mp4>" -map 0:v:0 -c:v copy -an -movflags +faststart "<deliverables/A-镜头名-终版.mp4>"
```

Package all approved silent clips cleanly with `zip -X` (no macOS metadata clutter).

---

## Stage 3: Extract Transparent Product Logo

If the user provides a website screenshot or light-background logo card instead of a transparent PNG:

1. Inspect the image dimensions and locate the tight logo bounding box `x0,y0,x1,y1`.
2. Run [scripts/extract_logo.py](./scripts/extract_logo.py):

```bash
python3 scripts/extract_logo.py \
  --input "<website_or_logo.jpg>" \
  --crop "x0,y0,x1,y1" \
  --output "<project_dir>/logo_transparent.png"
```

3. Inspect `logo_transparent.png` with `read_file` to confirm clean anti-aliased edges and zero background box.

---

## Stage 4: Brand Voiceover Script, Mandarin Neural TTS & Warm BGM

1. Draft a concise, unhurried Chinese voiceover script aligned to each shot's visual rhythm and the brand's website tone (origin + key selling point + hero brand tagline). Confirm the script and voice gender (`zh-CN-XiaoxiaoNeural` warm female or `zh-CN-YunxiNeural` warm male) with the user.
2. Save the timed segments to `script.json`:

```json
[
  {"id": "vo_a", "start": 0.65, "rate": "-8%", "text": "第一镜配音文案。"},
  {"id": "vo_b", "start": 7.80, "rate": "-8%", "text": "第二镜配音文案。"},
  {"id": "vo_c", "start": 14.60, "rate": "-3%", "text": "第三镜与品牌收尾文案。"}
]
```

3. Synthesize Mandarin neural VO + warm nylon-guitar/felt-piano BGM + smooth envelope ducking + `-16 LUFS` loudness master with [scripts/synth_voice_and_bgm.py](./scripts/synth_voice_and_bgm.py):

```bash
python3 scripts/synth_voice_and_bgm.py \
  --script "<project_dir>/script.json" \
  --duration 24.5 \
  --voice zh-CN-XiaoxiaoNeural \
  --out-dir "<project_dir>/audio"
```

4. **Mandatory Audio QA**: Listen to `audio/master_mix_final.wav` with `read_file` to verify:
   - All Chinese polyphones and place/brand names are pronounced accurately.
   - Voiceover finishes ~1.5–2.5s before the final fade-out so the ending musical chord resolves naturally.
   - BGM ducks smoothly under speech and blooms during transitions.

---

## Stage 5: Final Promo Compositing (Crossfades + Frosted Gradient Glass Logo Ending)

Run [scripts/compose_promo_video.py](./scripts/compose_promo_video.py) to stitch the approved clips with smooth crossfades, optional subtle top-left frosted-glass logo badge, progressive optical Gaussian-blur gradient frosted-glass Hero Logo reveal at the end, and mux the master audio:

```bash
python3 scripts/compose_promo_video.py \
  --clips "<A.mp4>" "<B.mp4>" "<C.mp4>" \
  --logo "<project_dir>/logo_transparent.png" \
  --tagline "<产地 · 品牌核心标语>" \
  --audio "<project_dir>/audio/master_mix_final.wav" \
  --xfade 0.8 \
  --end-hold 2.1 \
  --output "<project_dir>/品牌宣传片-终版.mp4"
```

Key options:
- `--glass-start <sec>`: Exact timestamp when background blur & frosted glass begin (align with the final brand-name phrase in the voiceover).
- `--blur-radius <px>`: Gaussian blur depth behind the frosted glass (default `24`).
- `--no-corner-badge`: Omit the subtle top-left frosted logo pill during the main footage.

---

## Stage 6: Final Verification

1. Run `ffprobe` on the final MP4 to verify resolution, `24fps`, H.264 + AAC `48kHz` stereo, and total duration.
2. Inspect the final MP4 with `read_file` to confirm:
   - Smooth crossfade transitions between every shot.
   - Clean progressive frosted-glass blur and centered Logo + tagline legibility on the ending card.
   - Synchronized voiceover and clean final fade-out.
