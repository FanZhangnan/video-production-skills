# 高级开篇背景模板与开源视觉库指南

**铁律：彻底禁止「纯黑死背景 + 画面中间一团单调红/蓝光晕」这种廉价 AI 模板开场！**
开篇前 3 秒决定观众划走还是留下来，必须根据产品气质从以下 4 套高级视觉方案中选择一套（或组合使用）：

---

## 方案 A：实景电影暗角画报风（Editorial Film Backdrop — 最推荐实体/消费/生活类）
- **视觉逻辑**：第 0 帧直接用**真实高质感实拍图**（门店阳光实景 / 产品特写，经 `image-generator` 生成或用户提供）铺满全屏，叠加轻微慢推（`scale 1.08 → 1.0`）+ 电影级非线性暗角遮罩 + 细腻胶片噪点（SVG `feTurbulence` 3% 叠加），前景压极简粗体大字与玻璃质感胶囊。
- **为什么高级**：一秒建立真实世界质感与高客单价氛围，像 Apple / 观夏 / 精品杂志大片，完全没有「空网页」感。

## 方案 B：开源 WebGPU 流体光影背景（HyperFrames Registry — 最推荐科技/SaaS/AI 类）
HyperFrames 官方开源组件库内置 **34 款 MIT 协议 WebGPU Shader / 艺术背景块**，直接一条命令安装到项目中作为背景层（无需手写简陋 CSS 渐变）：
```bash
# 查看全部 34 款开源背景组件
npx hyperframes catalog --tag background --json

# 按产品调性直接安装（安装后在 compositions/ 中挂载为底层 scene）
npx hyperframes add mesh-gradient      # 柔和珊瑚/暖橙/紫罗兰流体弥散渐变（Stripe/Linear 风格）
npx hyperframes add flowing-gradient   # 丝绸质感暖橙紫流光带
npx hyperframes add mk-background      # 极简发布会双色柔焦渐变底
npx hyperframes add marble             # 墨纹白底大理石动态纹理（极简高端消费/设计工具）
npx hyperframes add halftone-field     # 现代平面印刷网点动态光场（潮流/年轻社媒工具）
npx hyperframes add aurora             # 深邃极光幕布（开发者/AI 科技感）
npx hyperframes add sun-burst          # 奶油底复古放射阳光线条（国潮/温暖品牌）
```
- **搭配技巧**：在开源 Shader 背景上叠一层低不透明度细噪点 + 清晰的中心阅读安全区，保证文字 WCAG AA 对比度 `>= 4.5:1`。

## 方案 C：编辑部不对称实景分屏（Split-Screen Kinetic Editorial — 最适合强视觉冲击）
- **视觉逻辑**：画面按 `45% / 55%` 非对称切分——
  - 左侧（暖米白纸感底 + 细腻微网格）：超大号无衬线狠词标题 + 品牌色重点词 + 真实 App Logo 组合；
  - 右侧（全出血实景画框）：3 张真实产品/门店照片以 `0.6s` 节拍快速切换（带微推镜），前 2 秒直接拉满信息密度和真实烟火气！

## 方案 D：暖白建筑网格 + 动态纸纹流体（Warm Paper Studio — 最契合暖色系 SaaS）
- **视觉逻辑**：延续产品本身的暖米白底色（如 `#F6F4EF`），但加入**三层微深度**而不是死白一张纸：
  1. 缓慢漂移的双色暖调弥散大色块（杏桃暖光 + 浅亚麻米色，高斯柔化）；
  2. 极细的建筑蓝图十字坐标点阵（`opacity: 0.25`）；
  3. 画面四角轻盈飘浮的半透明真实产品卡片/社媒评论碎片（带真实景深差异）。

---

## 选型速查
- **实体门店 / 餐饮 / 健身 / 美业 / 农特产**：优先 **方案 A（实景暗角画报）** 或 **方案 C（不对称实景分屏）**
- **AI / SaaS / 效率 / 营销软件**：优先 **方案 B（`mesh-gradient` / `mk-background` / `halftone-field` 开源背景）** 或 **方案 C（实景分屏）**
- **设计感 / 极简高端品牌**：优先 **方案 B（`marble`）** 或 **方案 D（暖白建筑网格）**
