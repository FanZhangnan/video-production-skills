---
name: game-demo-video
description: >-
  End-to-end production workflow for web game and Bilibili Toy gameplay demo videos
  using deterministic 1080p30 lockstep recording, mobile 2x portrait picture-in-picture,
  local offline Mandarin neural voiceover (Kokoro ONNX), procedural two-stem BGM,
  HyperFrames composition and visual QA, 1920x1080 covers, and highlight clip export.
  Use when producing gameplay demo videos, showcase reels, or covers for HTML5/Phaser
  web games and Bilibili Toy interactive projects.
---

# 游戏实机演示视频制作（`game-demo-video`）

面向网页小游戏与 B站 Toy 互动作品的端到端实机演示视频制作流水线：产出 **1920×1080（16:9）30fps 成片 + 同步字幕 SRT + 1920×1080 封面 + 精华预告片段 + 可编辑 HyperFrames 工程**。

## 前置依赖检查

执行前确认本地已具备：
- `node` / `npx`、`ffmpeg` / `ffprobe`（macOS Homebrew 环境请在命令前显式注入 `export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"`）
- `hyperframes`（建议锁定已缓存版本，如 `npx --yes hyperframes@0.9.81`）
- Python 3.12 环境（含 `kokoro_onnx`、`misaki`、`soundfile`、`numpy`）及本地缓存的 `kokoro-v1.0.onnx`、`voices-v1.0.bin`
- 本地 Playwright（用于 30fps 锁步实录与 1920×1080 封面渲染）

---

## 标准 6 步流水线

### 第 1 步：叙事方案与导演规格
1. 输出 `STORYLINES.md`（写 3 套不同叙事角度，选定 1 套制作，其余 2 套留档备选）与 `SPEC.md`（用具体像素、帧数、色值、时长取代形容词，写明 BANNED 默认视觉雷区）。
2. 默认成片规格：**1920×1080（16:9 横屏）、30fps、总时长 75–98 秒**，以真实游戏实机画面为主体。

### 第 2 步：30fps 锁步实机录屏（桌面 1080p + 手机 2× 竖屏）
按 [references/recording-lockstep.md](./references/recording-lockstep.md) 录制 3–4 段核心实机素材：
1. **主线通关实录（1920×1080 @ 30fps）**：覆盖首页开局、核心操作、关键机制高潮与真实结算页。
2. **失败 / 反面演示实录（1920×1080 @ 30fps）**：用于开头悬念或中段规则对照（片内明确标注“另局示例”，绝不伪造一镜通关）。
3. **手机竖屏触控演示（390×844 @ 2x → 780×1688 @ 30fps）**：展示单手点按、拖拽或摇杆操作，供正片叠入右侧手机画中画。
4. 录制结束必须同步输出 `recording-events.json`（精确到帧的事件时间码），并用 `ffmpeg` 抽帧目视核验清晰度与 UI 完整性。

### 第 3 步：普通话口播 + 原创双轨配乐 + 母带混音
1. 编写 `approved-script.json`（按 5 幕结构分 6–7 段，自然口语，开头 6 秒抛冲突，结尾 10 秒落真实结算）。
2. 生成原创双轨 BGM（鼓轨 + 旋律轨）与动作 SFX：
   ```bash
   python scripts/generate_bgm_sfx.py --out-dir assets/audio --duration 100 --bpm 116
   ```
3. 合成离线普通话口播与逐句时间轴：
   ```bash
   python scripts/generate_voice_kokoro.py --script assets/audio/approved-script.json --out-dir assets/audio
   ```
   *(英文词如 `B` / `Toy` / `AI` / `Agent` 会自动映射为合法音素并通过词表校验；严禁跳过未知音素报错。)*
4. 按 [templates/cuts.template.json](./templates/cuts.template.json) 填入真实 `mediaStart`、`voiceStarts`、关键停顿抽鼓点包络及动作音效时间点，构建 HyperFrames 工程与 `audio-mix-plan.json`，运行两遍 `loudnorm` 母带混音：
   ```bash
   python scripts/mix_audio_loudnorm.py --plan audio-mix-plan.json --out assets/audio/mix.wav
   ```

### 第 4 步：HyperFrames 合约检查与视觉审片
按 [references/hyperframes-audio-qa.md](./references/hyperframes-audio-qa.md) 执行：
1. 校验零错误：`npx --yes hyperframes@0.9.81 check --json`（必须达成 `static / runtime / layout / contrast / craft / audio` 全部 `0 errors`）。
2. 生成审片接触表：`npx --yes hyperframes@0.9.81 snapshot --review --output qa/review-sheets`，**逐张目视检查** `review-beats.jpg`、`review-phone.jpg`、关键内切镜头与结尾定格帧，排查文字遮挡、字幕下延贴边、平移露背景色差边等问题并修复。
3. 写入 `REVIEW.md`（记录修复项与“音频经工具测量，未宣称人耳试听”的诚实声明）。

### 第 5 步：启动预览、渲染成片与硬指标终检
1. 开启后台实时预览并验证返回 `200 OK`：
   ```bash
   npx --yes hyperframes@0.9.81 preview --background --no-open --port 3011
   curl -sI http://127.0.0.1:3011 | head -n 1
   ```
2. 渲染最终 1080p30 MP4（开启 `--strict` 拦截 lint 错误）：
   ```bash
   npx --yes hyperframes@0.9.81 render --quality standard --strict --output "<输出目录>/<游戏名>-演示视频.mp4"
   ```
3. 运行终检脚本，验证 16:9 分辨率、时长达标、完整解码 0 报错、0 黑帧、`-16 ~ -14 LUFS` 与 `≤ -1 dBTP`：
   ```bash
   python scripts/verify_delivery_mp4.py --mp4 "<输出目录>/<游戏名>-演示视频.mp4" --min-sec 60
   ```

### 第 6 步：生成封面与精华预览片段
1. 渲染 1920×1080 高对比度游戏封面（左实机高潮帧 + 右大字钩子 + 醒目机制印章），并目视检查缩略图可读性。
2. 如需短片预告或实机配图，一键从主片切出 20–25 秒精华片段与 3 张 1080p 截图：
   ```bash
   bash scripts/export_highlight_clips.sh "<输出目录>/<游戏名>-演示视频.mp4" "<输出目录>/精华预览" 18 23
   ```
