# Viral Product Launch Film Craft & Zero-Error Checklist

Benchmarked against top GitHub product-launch skills (`EveryInc/product-launch-video`, `AKCodez/promo-video-skill`, `Vincentwei1021/video-shotcraft`) and HyperFrames launch-film standards.

## 1. Anti-PPT Rules (The 5 Core Craft Standards)

1. **Transitions With a Cause (NEVER Slide-Deck Fade-Outs!)**:
   - Never end a scene by fading everything out and sliding the next scene up with `power3.out`.
   - Every scene handoff must be **caused by an on-screen action**:
     - **Zoom-Through / Card Morph**: Big cursor clicks a feature card → camera pushes 1.8×–2.4× into that card with motion blur → card expands into the next scene's canvas.
     - **Whip / Directional Match-Cut**: Outgoing frame accelerates out (`power3.in`, 0.22s) in the same direction incoming frame lands (`expo.out`, 0.35s).
     - **Iris / Colour Flood**: Brand accent dot expands (`scale 1 -> 90`) to flood the canvas into a contrasting visual world (e.g., Dark Hook → Bright Warm Product Workspace → Deep Dark Social Radar → Frosted Glass Outro).
2. **Real Camera Language + Big Cursor + Render-Time Motion Blur**:
   - Enable `data-motion-blur="on"` on fast-moving scene roots so camera punch-ins, card morphs, and cursor glides get authentic filmic shutter blur.
   - Use a **big vector cursor** (`4–6%` of frame height, ~48–60px at 1080p) that enters from off-screen, glides onto the exact button/card, compresses on click (`scale 1 -> 0.84 -> 1`), and triggers the UI change on the **same frame** + a synced `click` SFX.
   - Cycle camera framing: wide establishing view → `1.6×–2.0×` punch-in onto the active control (`power2.inOut`, 0.45s) → hold while the UI acts → pull back to reveal the live output.
3. **Zero Fake Placeholders (Real Logos, Real Photos, Real Screens)**:
   - **Mandatory Official App Logos**: Always pull real 512×512 App Store icons via `scripts/fetch_app_logos.py` for every third-party platform mentioned (小红书, 抖音, 美团, 大众点评, 微信, B站, etc.). Never use plain text badges.
   - **Real Photography / Visuals**: Never draw colored gradient boxes labeled `门店环境.jpg`! Use real user photos or generate crisp editorial photography via `image-generator` so "upload 3 photos → generate video" shows genuine, mouth-watering visual proof.
   - **Real Brand Assets**: Extract the product's own transparent Logo (`scripts/extract_logo.py`) and use the real product screen as the frosted-glass outro backdrop.
4. **Multi-World Visual Contrast + Dynamic Typography**:
   - Alternate visual worlds so the viewer's eye stays hooked:
     - **World 1 (Dark High-Contrast Hook)**: Deep charcoal `#141312` ground, bold white/vermilion kinetic type, slot-machine industry keyword roll (`健身房 / 精品咖啡 / 美业沙龙`), glowing social comment bubbles.
     - **World 2 (Bright Authentic Product Workspace)**: Brand's true light UI (`#F6F4EF`), crisp shadows, 1.8× camera push-in, real photos morphing into a live 9:16 vertical video player & poster.
     - **World 3 (High-Contrast Dark Social Radar & Live Growth)**: Deep obsidian `#111113`, glowing Xiaohongshu/Douyin comment radar cards locking on with green `高意向` pings, live animated count-up metric (`0% → +320%` via GSAP numeric tween).
     - **World 4 (Performed Frosted-Glass Hero Logo Outro)**: Not a passive fade-in! Pre-blurred product backdrop crossfade + animated brand-dot "破圈" reveal into a luminous frosted gradient glass card + Logo + real CTA button.
   - Vary title entrances: word-by-word blur sharpen (`blur(8px) -> 0`), slot-machine roll, or colour-highlight sweep—never the same `y: 28 -> 0` slide on every scene.
5. **Beat-Locked Audio + Multi-Layer Foley SFX**:
   - Keep voiceover copy **punchy and short** (leave 0.5–1.0s silent breathing windows for UI actions and whooshes to shine).
   - Align major cuts and clicks to `beatmap.json` (112 BPM -> 1 bar = `2.1429s`, 1 beat = `0.5357s`).
   - Pair every visual action with its exact Foley cue via `synth_promo_audio.py --sfx`:
     - `click@t` on cursor clicks
     - `whoosh@t` on camera punch-ins and whip transitions
     - `chime@t` on social lead captures & published badges
     - `drop@t` on the Hero Logo reveal

## 2. Zero-Error HyperFrames Technical Checklist

- **Local Font Bundling (`.ttf` ONLY, NEVER `.ttc`!)**: Always extract and subset `Heiti SC Medium` (face 1 of `STHeiti Medium.ttc`) to `assets/fonts/BrandSans.ttf` via `scripts/extract_cn_font.py` and declare `@font-face` in `index.html` and every scene `<template>`. Raw `.ttc` collections silently fail in Chromium `@font-face` and fall back to Songti serif!
- **Pre-Blurred Outro Backdrop**: Generate `assets/images/backdrop-blurred.jpg` via `scripts/make_blurred_backdrop.py` and crossfade `opacity: 0 -> 1` instead of CSS `filter: blur()` on `<img>`.
- **Frame 0 Non-Empty**: Ensure the opening hook headline & brand cue are already visible on Frame 0 for crisp social thumbnails.
- **WCAG AA Contrast (>= 4.5:1)**: Muted text `#4F4C46` on light / `#B8B4AC` on dark; white-text badges use `#166B3A` green or `#B53324` brand red; body text `>= 28px` at 1080p.
- **GSAP Baselines**: Set `opacity: 0` in CSS on overlays entering after `t=0`; use `tl.fromTo()` inside scenes; never animate `display`/`visibility`/`autoAlpha` on `.clip`.
- **SPEC.md + Audit Loop**: Write `SPEC.md` before coding; run `npx hyperframes check --json` (must be **0 errors**); render MP4; inspect every second with `read_file` and critique pacing, contrast, and motion before delivering.
