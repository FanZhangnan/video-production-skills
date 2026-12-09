# Video Production Skills

> 面向 AI Coding Agent（Antigravity / Claude Code / Codex / Cursor 等）的端到端商业视频制作 Skill 合集。
>
> End-to-end commercial video production Agent Skills for HTML5 game demos, AI B-roll product commercials, and zero-credit HyperFrames product launch films.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)

---

## 包含的 Skills

| Skill | 定位与适用场景 | 核心能力 |
| :--- | :--- | :--- |
| [**`product-promo-hyperframes`**](./skills/product-promo-hyperframes/SKILL.md) | **零算力消耗的商业级产品发布会宣传片 & AI 商业拆解视频**（SaaS / App / 本地生活工具 / 消费品牌，1080p @ 30fps 横竖双版） | 三权分立 Subagent 双向门禁（`copy-director` / `motion-director` / `logo-animator`，开工并行设计 + 渲染后一票否决审片）、4 套高级开篇背景体系 + 34 款 WebGPU 开源着色器、9 大 `frame.` 级动效配方、App Store 官方 Logo 抓取、子集化中文字体 `.ttf` 提取、BPM 踩点普通话口播 + Foley 拟音（`-16 LUFS`）、定制 SVG+GSAP 动态 Logo 磨砂玻璃落版、**横转竖 `1080×1920` 五段式安全区重构、系列化极简封面（GPT Image 2.6 + Logo + 头像）、6~8 帧开头封面防闪帧封装与飞书三段式全平台交付单** |
| [**`product-promo-video`**](./skills/product-promo-video/SKILL.md) | **多镜头产品品牌宣传片**（Google Flow / 图生视频 I2V + 后期混音合成） | 严格逐帧质检的镜头筛选规范、无损静默分镜打包、透明底 Logo 抠图、普通话神经配音（`edge-tts`）与多音字核验、温暖原声 BGM + 平滑闪避母带（`-16 LUFS`）、丝滑叠化转场 + 渐进高斯模糊磨砂渐变玻璃 Hero Logo 落版 |
| [**`game-demo-video`**](./skills/game-demo-video/SKILL.md) | **网页游戏与 B站 Toy 实机演示视频**（1920×1080 @ 30fps 成片 + 封面 + 精华片段） | Playwright 30fps 锁步实机录屏（桌面 1080p + 手机 2× 竖屏画中画）、本地离线普通话口播（Kokoro ONNX + 英文音素词表校验）、程序化双轨 BGM 与动作 SFX、两遍 `loudnorm` 母带混音、HyperFrames 合约检查与审片接触表、1920×1080 封面与 20s 精华预告自动切出 |

---

## 快速安装

### 方式一：使用 `npx skills` 一键安装（推荐）

安装全部 3 个视频制作 Skill：

```bash
npx skills add FanZhangnan/video-production-skills
```

按需安装单个 Skill：

```bash
npx skills add FanZhangnan/video-production-skills --skill product-promo-hyperframes
npx skills add FanZhangnan/video-production-skills --skill product-promo-video
npx skills add FanZhangnan/video-production-skills --skill game-demo-video
```

### 方式二：手动复制到本地 Skill 目录

```bash
git clone https://github.com/FanZhangnan/video-production-skills.git

# Antigravity
cp -r video-production-skills/skills/* ~/.gemini/config/skills/

# Claude Code
cp -r video-production-skills/skills/* ~/.claude/skills/

# Codex / 其他 Agent
cp -r video-production-skills/skills/* ~/.agents/skills/
```

---

## 环境依赖

不同 Skill 按需依赖以下本地工具：

- **通用基础**：`ffmpeg` / `ffprobe`、`python3`（`numpy`、`scipy`、`Pillow`）
- **HyperFrames 合成**（`product-promo-hyperframes` / `game-demo-video`）：`node` / `npx`（`hyperframes`）、`fonttools`（中文字体子集化）
- **在线神经配音**（`product-promo-hyperframes` / `product-promo-video`）：`uvx`（免安装调用 `edge-tts`）
- **离线神经配音与锁步录屏**（`game-demo-video`）：Python 3.12（`kokoro_onnx`、`misaki`、`soundfile`）及本地 Playwright

---

## 仓库结构

```text
video-production-skills/
├── LICENSE
├── README.md
└── skills/
    ├── game-demo-video/
    │   ├── SKILL.md
    │   ├── references/
    │   │   ├── hyperframes-audio-qa.md
    │   │   └── recording-lockstep.md
    │   ├── scripts/
    │   │   ├── export_highlight_clips.sh
    │   │   ├── generate_bgm_sfx.py
    │   │   ├── generate_voice_kokoro.py
    │   │   ├── mix_audio_loudnorm.py
    │   │   └── verify_delivery_mp4.py
    │   └── templates/
    │       └── cuts.template.json
    ├── product-promo-hyperframes/
    │   ├── SKILL.md
    │   ├── references/
    │   │   ├── copywriting-playbook.md
    │   │   ├── horizontal-to-vertical-and-series-covers.md
    │   │   ├── hyperframes-promo-checklist.md
    │   │   ├── motion-recipes.md
    │   │   ├── opening-backgrounds.md
    │   │   └── subagents.md
    │   └── scripts/
    │       ├── extract_cn_font.py
    │       ├── extract_logo.py
    │       ├── fetch_app_logos.py
    │       ├── make_blurred_backdrop.py
    │       └── synth_promo_audio.py
    │   └── templates/
    │       └── feishu-delivery-template.md
    └── product-promo-video/
        ├── SKILL.md
        ├── references/
        │   └── flow-prompting-and-qa.md
        └── scripts/
            ├── compose_promo_video.py
            ├── extract_logo.py
            └── synth_voice_and_bgm.py
```

---

## License

[MIT](./LICENSE) © 2026 [Felix Fan](https://github.com/FanZhangnan)
