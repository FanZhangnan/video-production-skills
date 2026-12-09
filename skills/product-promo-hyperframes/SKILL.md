---
name: product-promo-hyperframes
description: >-
  Zero-Google-Flow, viral-grade HyperFrames 1080p/30fps product launch video
  workflow for SaaS, apps, local-business tools, and consumer brands. Includes
  specialized `copy-director` (human, anti-AI-jargon 4A ad copywriting) and
  `logo-animator` (custom SVG+GSAP brand Logo motion identity) subagents,
  4 premium opening background systems (editorial film, split-screen, warm paper,
  and 34 open-source HyperFrames WebGPU shaders), official App Store logo fetching
  (小红书/抖音/美团/大众点评/微信/B站), real imagery (zero placeholders),
  big-cursor camera punch-ins with render-time motion blur, BPM beat-locked
  Mandarin neural VO + Foley SFX at -16 LUFS, and performed frosted gradient glass
  Hero Logo outro. Use when creating a commercial product promo film without AI
  video credits (no Google Flow).
---

# Zero-Flow Viral Product Launch Film Workflow (HyperFrames)

Build commercial-grade `1080p @ 30fps` Chinese product launch films (16:9 landscape or 9:16 vertical) **without spending any Google Flow credits**.

**Before authoring any scene, read these 5 core references**:
- [references/copywriting-playbook.md](./references/copywriting-playbook.md) — 广告大厂「说人话」话术库与 AI 八股词黑名单
- [references/opening-backgrounds.md](./references/opening-backgrounds.md) — 4 套高级开篇视觉模板与 34 款 HyperFrames 开源背景选型（严禁廉价黑底配单调红光晕）
- [references/motion-recipes.md](./references/motion-recipes.md) — 9 大 `frame.` 级高级动效代码配方（按钮形变、Bento 重排、液态玻璃、斜切对比、光圈穿屏、满屏拉远显真机、跨设备拖拽、环形进度对勾、无缝循环）
- [references/subagents.md](./references/subagents.md) — `copy-director`（文案总监）与 `logo-animator`（品牌动态 Logo 设计师）Subagent 定义与编排
- [references/hyperframes-promo-checklist.md](./references/hyperframes-promo-checklist.md) — 反 PPT 铁律与 0 报错 HyperFrames 合规清单
- [references/horizontal-to-vertical-and-series-covers.md](./references/horizontal-to-vertical-and-series-covers.md) — 横转竖 `1080×1920` 五段式安全区重构、系列化封面（GPT Image 2.6 + Logo + 创作者头像）、6~8 帧开头封面封装与 iCloud 防隐藏交付铁律

---

## Stage 1: Phase A — Parallel 3-Subagent Kickoff & Real Assets

1. **Dispatch all 3 specialized Subagents in parallel AND KEEP their `conversationId`s** (see exact SystemPrompts & Veto Gate protocol in [references/subagents.md](./references/subagents.md)):
   - **`copy-director` (4A 广告文案总监)**：产出 2 套「说人话、零 AI 腔、80–100 字」的 4 幕口播与屏幕狠词。
   - **`motion-director` (动效与运镜总监)**：结合 `motion-recipes.md` 与 `opening-backgrounds.md`，锁死全片 4 幕的镜头语言、多场景同步切换运镜与 4+ 个高级动效配方（禁止静态左右 PPT）。
   - **`logo-animator` (品牌动态 Logo 设计师)**：用 `read_file` 拆解品牌 Logo 几何与寓意，定制 1.5–2.2 秒的专属 SVG + GSAP 动态 Logo 演绎模块（严禁静态 PNG 干巴淡入）。
2. **Initialize HyperFrames & extract transparent product Logo**:
   ```bash
   npx --yes hyperframes init <project_dir>/hf-project
   mkdir -p <project_dir>/hf-project/assets/{audio,images,fonts} <project_dir>/hf-project/compositions
   python3 scripts/extract_logo.py \
     --input "<product_screenshot.jpg>" --crop "x0,y0,x1,y1" \
     --output "<project_dir>/hf-project/assets/images/brand-logo.png"
   ```
3. **Fetch REAL official third-party App Logos** (mandatory whenever external apps are referenced):
   ```bash
   python3 scripts/fetch_app_logos.py \
     --apps xhs douyin \
     --out-dir "<project_dir>/hf-project/assets/images"
   ```
4. **Choose a premium Opening Background** from [references/opening-backgrounds.md](./references/opening-backgrounds.md) (Editorial Film Photo, Split-Screen Collage, Warm Paper Studio, or an open-source WebGPU shader via `npx hyperframes add mesh-gradient` / `mk-background` / `marble` / `halftone-field`).
5. **Stage real visuals & pre-blurred outro backdrop** (zero CSS placeholder boxes!):
   ```bash
   python3 scripts/make_blurred_backdrop.py \
     --input "<project_dir>/hf-project/assets/images/backdrop-real.jpg" \
     --radius 22 \
     --output "<project_dir>/hf-project/assets/images/backdrop-blurred.jpg"
   ```

---

## Stage 2: Audio-First Beatmap, Mandarin VO & Foley SFX Master

Run [scripts/synth_promo_audio.py](./scripts/synth_promo_audio.py) using the `copy-director`-approved human script to synthesize Mandarin VO (`edge-tts`), export `beatmap.json`, layer typed Foley SFX (`click`, `whoosh`, `chime`, `drop`, `riser`), and master to `-16 LUFS`:

```bash
python3 scripts/synth_promo_audio.py \
  --script "<project_dir>/script.json" \
  --duration 27.86 \
  --mood upbeat \
  --bpm 112 \
  --sfx "riser@4.75,whoosh@5.25,click@6.96,whoosh@9.64,click@10.18,whoosh@14.38,chime@15.54,chime@16.61,chime@17.68,whoosh@18.75,chime@19.82,drop@22.50" \
  --out-dir "<project_dir>/hf-project/assets/audio"
```

**Mandatory Audio QA**: Listen to `assets/audio/master_promo.wav` via `read_file` to verify Chinese polyphones, natural conversational cadence, and tight Foley sync.

---

## Stage 3: Author Multi-World HyperFrames Composition + Subsetted `.ttf` Font

1. Author `index.html` + 4 scene files in `compositions/` following `hyperframes-promo-checklist.md`:
   - Opening scene uses one of the 4 premium background systems (never a plain black ground with a single red glow).
   - Product UI scene uses `data-motion-blur="on"`, big vector cursor (`54px`) clicking real controls, `1.4×–1.9×` camera punch-ins, real photos, and causal transitions.
   - Outro scene integrates `logo-animator`'s custom SVG+GSAP dynamic Logo motion on top of the pre-blurred frosted gradient glass card + real CTA pill.
2. **Extract subsetted Chinese `.ttf` font** (NEVER raw `.ttc` — Chromium `@font-face` silently falls back to Songti serif on `.ttc`!):
   ```bash
   python3 scripts/extract_cn_font.py \
     --project <project_dir>/hf-project \
     --output <project_dir>/hf-project/assets/fonts/BrandSans.ttf
   ```

---

## Stage 4: Zero-Error Check, Draft Render & Mandatory Phase B Subagent Veto Gate

1. Run `npx hyperframes check --json` inside `<project_dir>/hf-project` and fix **all** errors (`0 errors` across lint, runtime, layout, motion, contrast, craft, audio).
2. Render draft 1080p 30fps MP4:
   ```bash
   npx hyperframes render --output "<project_dir>/<产品名>-宣传片-1080p终版.mp4" --fps 30
   ```
3. **MANDATORY Phase B Post-Render Audit (NEVER deliver before this passes!)**:
   - Use `send_message` to wake up the **same 3 Subagents** (`id_copy`, `id_motion`, `id_logo`) with the exact rendered MP4 path.
   - Each Subagent MUST call `read_file` on the rendered MP4 to inspect their own domain (copy & audio sync / motion recipes & synced backgrounds & fonts & App Logos / custom animated brand Logo & frosted-glass outro) and return `VERDICT: PASS` or `VERDICT: REJECT` with exact timestamps.
   - **Veto Rule**: If ANY Subagent returns `REJECT`, fix every flagged timestamp, re-render, and re-submit via `send_message` until **all 3 return `VERDICT: PASS`**. Only then deliver the final MP4 to the user.
