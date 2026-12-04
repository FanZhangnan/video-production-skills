# HyperFrames 合约、音频混音与视觉审片标准

## 1. HyperFrames 关键合约（防 `check` 报错）

- **嵌套视频定时规则**：绝不要给包裹 `<video>` 的容器（如 `.camera` 或 `.phone-dock`）同时添加 `data-start` / `data-duration`；应让外层容器保持无定时（仅由 GSAP 控制 `x/y/scale/opacity`），把 `id`、`class="clip"`、`data-start`、`data-duration`、`data-media-start`、`data-hf-media-start-basis="local"` 写在 `<video>` 本身上。
- **唯一 `id` 强制要求**：所有定时 `<video>`、`<img>`、`<audio>` 必须具备唯一 `id`，否则渲染器无法识别导致画面冻结。
- **中文字体显式本地化**：将可分发中文字体（如 Noto Sans SC 600 `.ttf`）放在项目 `assets/fonts/` 中并用 `@font-face` 引入，避免渲染环境字体回退。
- **双行字幕防裁切**：使用 `box-decoration-break: clone` 渲染背景条时，将 `line-height` 设为 `1.38–1.42`、`padding: 7px 18px`，防止英文下延（如 `Toy`、`g`、`y`）贴边。
- **单母带音轨防重播**：渲染与预览阶段只挂载最终母带 `assets/audio/mix.wav`，原始分轨保留在 `audio-mix-plan.json` 供二次混音，切勿同时播放分轨和母带。

## 2. 音频客观指标与诚实声明

- **配音标准化**：单段 Kokoro ONNX 普通话配音先独立标准化至 `-18 LUFS / -3 dBTP / 48kHz`。
- **翻车张力处理**：在错答注销或破产崩盘瞬间，将鼓轨（`bgm-drums-stem.wav`）包络拉至 `0` 制造 1.5–3.8 秒冷场，再在逆袭切镜瞬间恢复满编节拍。
- **两遍母带响度**：`mix_audio_loudnorm.py` 先测一遍全片响度，再以 `linear=true` 执行第二遍 `loudnorm=I=-15:TP=-1.5:LRA=7`，确保最终 MP4 落在 **`-16 ~ -14 LUFS`**、真峰值 **`≤ -1.0 dBTP`**。
- **诚实交付原则**：在 `REVIEW.md` 和交付说明中明确写清“音频响度、真峰值与完整解码经工具链实测通过，未宣称经过人耳主观试听”，提醒用户上传前快速通听。

## 3. 视觉审片清单（`snapshot --review` 必查项）

每次渲染前运行 `npx --yes hyperframes@0.9.81 snapshot --review` 并目视检查以下 5 项：
1. **开头 0–3 秒**：钩子标题是否与游戏顶部 HUD 重叠？画面主体是否一眼看懂冲突？
2. **手机画中画镜头**：桌面端与右侧手机机身框之间是否有干净间距？手势/拖拽浮标是否清晰？
3. **关键可读镜头**：题目/提示/关键数值在手机 360px 缩略预览（`review-phone.jpg`）下是否依然能读清？
4. **结尾结算与 CTA**：左下/左侧行动号召卡与结算弹窗之间是否完全不碰边？平移镜头后背景 `.film-ground` 与视频边缘色值是否一致、无竖向色差缝？
5. **原速保护镜头**：核心机制演示（如电梯 4.5s 出梯、5s 聚聊窗口等）是否全程 1.0× 原速无跳切？
